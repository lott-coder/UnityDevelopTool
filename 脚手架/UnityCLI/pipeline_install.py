"""Install the workstation client and the bundled Unity 2021.3 Pipeline package."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

import mcp_install


PACKAGE = "com.unity.pipeline"
VERSION = "0.7.0-exp.1-compat2021.6"
PACKAGE_PATH = "Packages/" + PACKAGE
BUNDLE = Path(__file__).with_name(f"{PACKAGE}-{VERSION}.tgz")
SHA256 = "5a84eaf4cfc48f8a546afb02818467bf29e2983bf6603e082913d0c44fc3df8b"


def package_state(project, safe_path, unity_version):
    if not unity_version.startswith("2021.3."):
        return False, False
    managed, missing = mcp_install.package_state(
        project, safe_path, package=PACKAGE, version=VERSION, check_existing=None,
        required=("Editor/Unity.Pipeline.Editor.asmdef", "Editor/EditorPipelineStartup.cs"))
    lock = project / "Packages/packages-lock.json"
    if missing and not (project / PACKAGE_PATH / mcp_install.STAMP).is_file() and lock.is_file():
        entry = json.loads(lock.read_text(encoding="utf-8-sig")).get("dependencies", {}).get(PACKAGE, {})
        if entry.get("depth", 0) > 0 and entry.get("source") != "embedded":
            return False, False
    return managed, missing


def package_bytes():
    data = BUNDLE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Pipeline bundle failed SHA-256 verification: {BUNDLE}")
    return data


def install_package(project):
    mcp_install.install_embedded(project, PACKAGE, VERSION, package_bytes())


def windows_client():
    if os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64"):
        return Path(os.environ["LOCALAPPDATA"]) / "Unity/bin/unity.exe"
    return None


def check_client(exe):
    result = subprocess.run([str(exe), "help", "command"], capture_output=True, timeout=20)
    if result.returncode or b"--project-path" not in result.stdout:
        raise ValueError(f"Existing Unity CLI does not support command --project-path: {exe}. "
                         "Update the client before retrying.")


def install_client(exe):
    script = Path(__file__).with_name("Install-UnityCLI.ps1")
    # Windows PowerShell needs its own module path even when the parent is PowerShell 7.
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-File", str(script)], env=env, check=True)
    check_client(exe)
