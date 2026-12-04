"""Install the pinned ParrelSync plugin, or use the project's existing dependency."""
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile


NAME = "com.veriorpies.parrelsync"
PACKAGE_PATH = "Packages/" + NAME
VERSION = "1.5.3"
BUNDLE = "packages/ParrelSync-" + VERSION + ".zip"
SHA256 = "bb7e98d0798204ccb8abb4f4b5d164af2f6dbbfd7e81723f0ae0dc69f881faa1"
STAMP = ".unity-tools-installed"


def check_manager(script, *, allow_unrelated=False):
    if script.is_file():
        code = script.read_text(encoding="utf-8-sig")
        is_parrelsync = re.search(r"\bnamespace\s+ParrelSync\b", code)
        if not is_parrelsync and allow_unrelated:
            return False
        if is_parrelsync and all(re.search(r"\b" + method + r"\s*\(", code)
                                 for method in ("CreateCloneFromCurrent", "GetCloneProjectsPath")):
            return True
    raise ValueError("ParrelSync clone API missing in " + str(script))


def project_dependency(project):
    packages = project / "Packages"
    for meta in packages.glob("*/package.json"):
        if json.loads(meta.read_text(encoding="utf-8-sig")).get("name") == NAME:
            check_manager(meta.parent / "Editor/ClonesManager.cs")
            return str(meta.parent)
    manifest = packages / "manifest.json"
    if manifest.is_file():
        deps = json.loads(manifest.read_text(encoding="utf-8-sig")).get("dependencies", {})
        if NAME in deps:
            pin = deps[NAME]
            if not isinstance(pin, str) or not pin.strip():
                raise ValueError("Empty ParrelSync dependency in " + str(manifest))
            if pin.startswith("file:"):
                local = packages / pin[5:]
                if local.is_dir():
                    check_manager(local / "Editor/ClonesManager.cs")
                elif not local.is_file():
                    raise ValueError("Missing local ParrelSync dependency: " + str(local))
            return "declared in Packages/manifest.json (resolved by Unity)"
    lock = packages / "packages-lock.json"
    if lock.is_file():
        resolved = json.loads(lock.read_text(encoding="utf-8-sig")).get("dependencies", {}).get(NAME, {})
        if resolved.get("depth", 0) > 0:
            return "transitive dependency in Packages/packages-lock.json (resolved by Unity)"
    for script in (project / "Assets").rglob("ClonesManager.cs"):
        if script.is_file() and check_manager(script, allow_unrelated=True):
            return str(script.parent)
    return None


def plan(project, safe_path):
    """Return the reused dependency, files for atomic installation, and missing managed files."""
    target = project / PACKAGE_PATH
    marker = target / STAMP
    if not marker.is_file():
        existing = project_dependency(project)
        if existing:
            return existing, {}, []
        if target.exists():
            raise ValueError("Conflicting ParrelSync package directory: " + str(target))
    safe_path(project, PACKAGE_PATH + "/" + STAMP)
    data = (Path(__file__).parent / BUNDLE).read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("ParrelSync distribution failed SHA-256 verification: " + BUNDLE)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    files[STAMP] = VERSION.encode("ascii")
    if not marker.is_file():
        return None, files, []
    missing = []
    for name, content in files.items():
        path = safe_path(project, PACKAGE_PATH + "/" + name)
        if not path.exists():
            missing.append((path, content, None))
        elif path.read_bytes() != content:
            raise ValueError("Locally modified ParrelSync package file: " + str(path))
    return None, {}, missing


def install_package(project, files):
    target = project / PACKAGE_PATH
    target.parent.mkdir(exist_ok=True)
    state = project / ".unity-tools"
    state.mkdir(exist_ok=True)
    # UPM should see the complete plugin on its first import.
    with tempfile.TemporaryDirectory(dir=state) as stage:
        unpacked = Path(stage) / NAME
        for name, content in files.items():
            path = unpacked / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        try:
            unpacked.rename(target)
        except OSError:
            if not all((target / name).is_file() and (target / name).read_bytes() == content
                       for name, content in files.items()):
                raise
