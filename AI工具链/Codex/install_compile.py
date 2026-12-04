"""Require a fresh compile receipt from the Unity project selected for installation."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

from archive_store import exclusive, publish, retry_io
from run_unity_tests import check_editor, editor_is_open


def project_version(project):
    path = project / "ProjectSettings/ProjectVersion.txt"
    match = re.search(r"^m_EditorVersion:\s*(\S+)", path.read_text(encoding="utf-8-sig"), re.M)
    if not match:
        raise ValueError("Missing m_EditorVersion in " + str(path))
    return match.group(1)


def find_editor(project, selected):
    version = project_version(project)
    configured = selected or os.environ.get("UNITY_EDITOR")
    if configured:
        candidates = [Path(configured)]
    else:
        candidates = []
        if sys.platform == "win32":
            hub = Path(os.environ.get("APPDATA", "")) / "UnityHub"
            default = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Unity/Hub/Editor"
            binary = "Editor/Unity.exe"
        elif sys.platform == "darwin":
            hub = Path.home() / "Library/Application Support/UnityHub"
            default, binary = Path("/Applications/Unity/Hub/Editor"), "Unity.app/Contents/MacOS/Unity"
        else:
            hub = Path.home() / ".config/UnityHub"
            default, binary = Path.home() / "Unity/Hub/Editor", "Editor/Unity"
        candidates.append(default / version / binary)
        for name in ("editors-v2.json", "editors.json"):
            file = hub / name
            if file.is_file():
                record = json.loads(file.read_text(encoding="utf-8-sig"))
                rows = record.get("data", []) if name == "editors-v2.json" else record.values()
                for row in rows:
                    if isinstance(row, dict) and row.get("version") == version:
                        candidates.extend(Path(s) for s in row.get("location", []))
    for exe in candidates:
        if exe.is_file():
            check_editor(project, exe)
            return exe.resolve()
    raise ValueError("Unity {} is required to compile {}. Set --editor or UNITY_EDITOR.".format(version, project))


def wake_editor(project):
    # A previously open Editor may not have imported the new verification hook yet.
    cli = shutil.which("unity-mcp")
    if not cli:
        return
    assets = (project / "Assets").as_posix()
    instance = hashlib.sha1(assets.encode()).hexdigest()[:16]
    source = ("if (UnityEngine.Application.dataPath != " + json.dumps(assets) +
              " || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode) return false; "
              "UnityEditor.PackageManager.Client.Resolve(); "
              "UnityEditor.EditorApplication.delayCall += () => UnityEditor.AssetDatabase.Refresh(); return true;")
    try:
        subprocess.run([cli, "--instance", instance, "--timeout", "5", "--format", "json", "code", "execute", source],
                       capture_output=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        pass  # The target hook also works without a connected MCP session.


def check_receipt(file, project, token, version):
    if not file.is_file():
        raise ValueError("Unity did not confirm compilation for " + str(project))
    result = json.loads(file.read_text(encoding="utf-8-sig"))
    if (result.get("token") != token or Path(result.get("project", "")).resolve() != project
            or result.get("unity") != version):
        raise ValueError("Compile receipt does not match this installation: " + str(file))
    if result.get("passed") is not True:
        raise ValueError("Target compilation failed: " + str(result.get("detail")) + " | " + str(file))
    if version.startswith("2021.3.") and not any(
            part.startswith("com.unity.pipeline@") for part in result["detail"].split(", ")):
        raise ValueError("The target compile receipt does not confirm Unity Pipeline: " + str(file))
    return result["detail"]


def verify(project, selected, timeout, safe_path):
    version = project_version(project)
    lockfile = project / "Temp/UnityLockfile"
    token = uuid.uuid4().hex
    directory = ".unity-tools/compile/"
    request = safe_path(project, directory + "request")
    receipt = safe_path(project, directory + token + ".json")
    log = safe_path(project, directory + token + ".log")
    with exclusive(request.parent):
        print("Verifying target compilation: " + str(project), flush=True)
        publish(request, token.encode("ascii"))
        try:
            deadline = time.monotonic() + timeout
            if editor_is_open(lockfile):
                wake_editor(project)
                while not receipt.is_file() and editor_is_open(lockfile):
                    if time.monotonic() >= deadline:
                        raise ValueError("Timed out waiting for the target Editor to compile. Check its Console and "
                                         "refresh packages, or close it and rerun: " + str(project))
                    time.sleep(0.5)
            if not receipt.is_file():
                editor = find_editor(project, selected)
                args = [str(editor), "-batchmode", "-nographics", "-forgetProjectPath", "-projectPath", str(project),
                        "-executeMethod", "UnityDevelopTool.Editor.InstallCompilation.VerifyBatch",
                        "-quit", "-logFile", str(log)]
                try:
                    run = subprocess.run(args, timeout=max(1, deadline - time.monotonic()))
                except subprocess.TimeoutExpired as exc:
                    raise ValueError("Target compilation timed out. Unity log: " + str(log)) from exc
                if run.returncode or not receipt.is_file():
                    raise ValueError("Unity did not complete target compilation (exit {}). Log: {}".format(run.returncode, log))
            detail = check_receipt(receipt, project, token, version)
            print("Target compilation passed: {} | {} | {}".format(project, detail, receipt))
        finally:
            retry_io(request.unlink, missing_ok=True)
