"""Install the pinned upstream Unity package locally, alongside the project bootstrap."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen


PACKAGE = "com.coplaydev.unity-mcp"
VERSION = "10.3.0"
PACKAGE_PATH = "Packages/" + PACKAGE
BOOTSTRAP = "Packages/com.unitydeveloptool.mcp-startup"
STAMP = ".unity-tools-installed"
INVENTORY = "packages/embedded-files.json"
SHA256 = "ce3db94435c5de80dc7ded639fa09151a9a86a7ddeb889467020ee0b5e1ed5e8"


def check_version(version, source):
    # Git and file dependencies have their actual version in the resolved package.json.
    match = re.match(r"^(\d+)\.(\d+)\.", version)
    if match and tuple(map(int, match.groups())) < (10, 3):
        raise ValueError("Unity MCP startup needs MCP for Unity 10.3.0 or later. "
                         "Existing version {} in {}".format(version, source))


def package_state(project, safe_path, *, package=PACKAGE, version=VERSION,
                  required=("Editor/MCPForUnity.Editor.asmdef", "Editor/Services/MCPServiceLocator.cs"),
                  check_existing=check_version):
    """Return (locally managed path, needs installation). Respect team-owned packages."""
    package_path = "Packages/" + package
    folder = project / package_path
    stamp = safe_path(project, package_path + "/" + STAMP)
    if stamp.is_file():
        paths = [safe_path(project, package_path + "/" + rel) for rel in ("package.json", *required)]
        if stamp.read_text(encoding="ascii").strip() != version:
            raise ValueError(f"Unexpected {package} package identity in {folder}")
        if paths[0].is_file():
            meta = json.loads(paths[0].read_text(encoding="utf-8-sig"))
            if (meta.get("name"), meta.get("version")) != (package, version):
                raise ValueError(f"Unexpected {package} package identity in {folder}")
        return True, not all(path.is_file() for path in paths)
    for manifest in (project / "Packages").glob("*/package.json"):
        meta = json.loads(manifest.read_text(encoding="utf-8-sig"))
        if meta.get("name") == package:
            if check_existing:
                check_existing(meta["version"], manifest)
            return False, False
    if folder.exists():
        raise ValueError(f"Conflicting {package} directory: {folder}")
    manifest = safe_path(project, "Packages/manifest.json")
    if manifest.exists():
        dependencies = json.loads(manifest.read_text(encoding="utf-8-sig")).get("dependencies", {})
        if package in dependencies:
            if check_existing:
                check_existing(dependencies[package], manifest)
            return False, False
    return True, True


def package_bytes():
    local = os.environ.get("LOCALAPPDATA")
    cache = Path(local) / "Unity/cache" if local else Path.home() / "Library/Unity/cache"
    cached = cache / "npm/package.openupm.com" / PACKAGE / VERSION / "package.tgz"
    if cached.is_file():
        data = cached.read_bytes()
        if hashlib.sha256(data).hexdigest() == SHA256:
            return data
    url = "https://package.openupm.com/{0}/-/{0}-{1}.tgz".format(PACKAGE, VERSION)
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Unity MCP download failed SHA-256 verification: " + url)
    return data


def install_package(project):
    install_embedded(project, PACKAGE, VERSION, package_bytes())


def embedded_files(package, data):
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            rel = PurePosixPath(member.name)
            if not rel.parts or rel.parts[0] != "package" or ".." in rel.parts:
                raise ValueError(f"Unexpected {package} archive path: {member.name}")
            if member.isdir():
                continue
            if not member.isfile() or len(rel.parts) < 2:
                raise ValueError(f"Unexpected {package} archive member: {member.name}")
            with archive.extractfile(member) as stream:
                yield PurePosixPath(*rel.parts[1:]), stream.read()


def inspect_managed(project, module, safe_path):
    """Check only the pinned files of a stamped install. Never fetch or extract during doctor."""
    folder = project / module.PACKAGE_PATH
    record = json.loads((Path(__file__).parent / INVENTORY).read_text(encoding="utf-8"))[module.PACKAGE]
    if (record["version"] != module.VERSION or record["archive"] != module.SHA256
            or "package.json" not in record["files"]):
        raise ValueError("Stale embedded package inventory: " + module.PACKAGE)
    # Scandir reuses directory metadata on Windows. Skip unowned subtrees entirely.
    files = record["files"]
    missing, modified, directories = set(files), [], set()
    for name in files:
        if not name or "\\" in name or ":" in name or any(p in ("", ".", "..") for p in name.split("/")):
            raise ValueError("Invalid embedded package member: " + name)
        parent = name.rpartition("/")[0]
        while parent and parent not in directories:
            directories.add(parent)
            parent = parent.rpartition("/")[0]
    pending = [(folder, "")]
    while pending:
        parent, prefix = pending.pop()
        with os.scandir(parent) as entries:
            for entry in entries:
                name = prefix + entry.name
                if name not in directories and name not in files:
                    continue
                info = entry.stat(follow_symlinks=False)
                expected_type = stat.S_ISDIR if name in directories else stat.S_ISREG
                if (not expected_type(info.st_mode) or
                        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                    raise ValueError("Unexpected or linked package path: " + entry.path)
                if name in directories:
                    pending.append((entry.path, name + "/"))
                    continue
                with open(entry.path, "rb") as stream:
                    digest = hashlib.sha256(stream.read()).hexdigest()
                if digest != files[name]:
                    modified.append(entry.path)
                missing.remove(name)
    # A case-insensitive filesystem can resolve a member even when the directory
    # listing uses a different spelling. Match the repairer's path semantics.
    for name in tuple(missing):
        path = safe_path(project, module.PACKAGE_PATH + "/" + name)
        if path.is_file():
            if hashlib.sha256(path.read_bytes()).hexdigest() != files[name]:
                modified.append(str(path))
            missing.remove(name)
    return missing, sorted(modified)


def repair_embedded(project, package, data, safe_path, expected_missing):
    missing = []
    for name, content in embedded_files(package, data):
        if name.as_posix() not in expected_missing:
            continue
        path = safe_path(project, f"Packages/{package}/{name}")
        if not path.exists():
            missing.append((path, content, None))
    return missing


def install_embedded(project, package, version, data):
    target = project / "Packages" / package
    target.parent.mkdir(parents=True, exist_ok=True)
    # Keep partial downloads/extractions outside Packages so UPM sees one complete package.
    with tempfile.TemporaryDirectory(dir=project / ".unity-tools") as stage:
        unpacked = Path(stage) / package
        for rel, content in embedded_files(package, data):
            path = unpacked.joinpath(*rel.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(content)
        (unpacked / STAMP).write_text(version, encoding="ascii")
        try:
            unpacked.rename(target)
        except OSError:
            if not (target / STAMP).is_file():
                raise


def uv_location(project):
    private = project / ".unity-tools/mcp-venv" / ("Scripts" if os.name == "nt" else "bin")
    for name in ("uvx", "uv"):
        exe = shutil.which(name, path=str(private)) or shutil.which(name)
        if exe:
            return Path(exe).absolute().parent
    return None


def install_uv(project):
    env = project / ".unity-tools/mcp-venv"
    subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    subprocess.run([str(python), "-m", "pip", "install", "uv"], check=True)
    location = uv_location(project)
    if location is None:
        raise ValueError("uv installation incomplete in " + str(env))
    return location
