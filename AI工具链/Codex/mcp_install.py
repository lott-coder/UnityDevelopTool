"""Install the pinned upstream Unity package locally, alongside the project bootstrap."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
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
SHA256 = "ce3db94435c5de80dc7ded639fa09151a9a86a7ddeb889467020ee0b5e1ed5e8"


def check_version(version, source):
    # Git and file dependencies have their actual version in the resolved package.json.
    match = re.match(r"^(\d+)\.(\d+)\.", version)
    if match and tuple(map(int, match.groups())) < (10, 3):
        raise ValueError("Unity MCP startup needs MCP for Unity 10.3.0 or later. "
                         "Existing version {} in {}".format(version, source))


def package_state(project, safe_path):
    """Return (locally managed path, needs installation). Respect team-owned packages."""
    folder = project / PACKAGE_PATH
    stamp = safe_path(project, PACKAGE_PATH + "/" + STAMP)
    if stamp.is_file():
        for rel in ("package.json", "Editor/MCPForUnity.Editor.asmdef", "Editor/Services/MCPServiceLocator.cs"):
            if not safe_path(project, PACKAGE_PATH + "/" + rel).is_file():
                raise ValueError("Incomplete Unity MCP package: " + str(folder / rel))
        meta = json.loads((folder / "package.json").read_text(encoding="utf-8-sig"))
        if (meta.get("name"), meta.get("version")) != (PACKAGE, VERSION):
            raise ValueError("Unexpected Unity MCP package identity in " + str(folder))
        return True, False
    for manifest in (project / "Packages").glob("*/package.json"):
        meta = json.loads(manifest.read_text(encoding="utf-8-sig"))
        if meta.get("name") == PACKAGE:
            check_version(meta["version"], manifest)
            return False, False
    if folder.exists():
        raise ValueError("Conflicting Unity MCP package directory: " + str(folder))
    manifest = safe_path(project, "Packages/manifest.json")
    if manifest.exists():
        dependencies = json.loads(manifest.read_text(encoding="utf-8-sig")).get("dependencies", {})
        if PACKAGE in dependencies:
            check_version(dependencies[PACKAGE], manifest)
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
    target = project / PACKAGE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    # Keep partial downloads/extractions outside Packages so UPM sees one complete package.
    with tempfile.TemporaryDirectory(dir=project / ".unity-tools") as stage:
        unpacked = Path(stage) / PACKAGE
        with tarfile.open(fileobj=io.BytesIO(package_bytes()), mode="r:gz") as archive:
            for member in archive:
                rel = PurePosixPath(member.name)
                if not rel.parts or rel.parts[0] != "package" or ".." in rel.parts:
                    raise ValueError("Unexpected Unity MCP archive path: " + member.name)
                path = unpacked.joinpath(*rel.parts[1:])
                if member.isdir():
                    path.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.extractfile(member) as src, path.open("xb") as dest:
                        shutil.copyfileobj(src, dest)
                else:
                    raise ValueError("Unexpected Unity MCP archive member: " + member.name)
        (unpacked / STAMP).write_text(VERSION, encoding="ascii")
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
