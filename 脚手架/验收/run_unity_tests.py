"""Run the project's matching Unity editor and report fresh NUnit results. Python 3.8+."""
import argparse
from collections import Counter
from contextlib import contextmanager
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET


BOOTSTRAP_PACKAGE = "Packages/com.unitydeveloptool.mcp-startup"
EXCEPTION_HEADER = re.compile(r"^(?:Unhandled Exception:\s*)?([\w.+]*Exception):(?:\s|$)")
PIPELINE_SCAN = "at Unity.Pipeline.RuntimePipelineDriver.ShouldScanForCodeReload"


def check_editor(project, editor):
    version_file = project / "ProjectSettings/ProjectVersion.txt"
    if not (project / "Assets").is_dir() or not version_file.is_file():
        raise ValueError("Expected a Unity project with Assets/ and ProjectSettings/ProjectVersion.txt")
    if not editor.is_file():
        raise ValueError("Select the Unity editor executable, e.g. .../Editor/Unity.exe")
    match = re.search(r"^m_EditorVersion:\s*(\S+)", version_file.read_text(encoding="utf-8-sig"), re.M)
    if not match:
        raise ValueError("Missing m_EditorVersion in " + str(version_file))
    version = match.group(1)
    version_check = subprocess.run([str(editor), "-version"], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=30)
    reported = version_check.stdout.decode("utf-8", errors="replace").strip()
    if version_check.returncode or version not in reported.split():
        raise ValueError("Project needs Unity {}. Selected editor reported {!r}.".format(version, reported[:180]))
    return version


def assembly_name(value):
    name = value.strip()
    if name.lower().endswith(".dll"):
        name = name[:-4]
    if not name or any(char in name for char in "/\\;"):
        raise argparse.ArgumentTypeError("Use one assembly name from the asmdef per --assembly.")
    return name


def inspect_xml(path, expected_assemblies=()):
    root = ET.parse(path).getroot()
    if root.tag != "test-run":
        raise ValueError("Expected NUnit test-run root in " + str(path))
    cases = root.findall(".//test-case")
    counts = Counter(test.get("result", "Unknown") for test in cases)
    print("Passed: {}  Failed: {}  Skipped: {}  Inconclusive: {}".format(
        counts["Passed"], counts["Failed"], counts["Skipped"], counts["Inconclusive"]))
    for test in cases:
        if test.get("result") == "Failed":
            print("Failed test: " + (test.get("fullname") or test.get("name") or "(unnamed)"))
    if counts["Failed"] or root.get("result") == "Failed":
        return 1
    if expected_assemblies:
        passed_assemblies = set()
        for suite in root.iterfind(".//test-suite[@type='Assembly']"):
            name = suite.get("name") or suite.get("fullname", "")
            if name and suite.find(".//test-case[@result='Passed']") is not None:
                # Unity may write a DLL path with separators from the machine that ran the tests.
                filename = name.replace("\\", "/").rsplit("/", 1)[-1]
                passed_assemblies.add(re.sub(r"\.dll$", "", filename, flags=re.I).casefold())
        missing = [name for name in expected_assemblies if name.casefold() not in passed_assemblies]
        if missing:
            raise ValueError("No passing test in expected assembly: " + ", ".join(missing))
    unexpected = set(counts) - {"Passed", "Skipped"}
    if unexpected or not counts["Passed"] or root.get("result") != "Passed":
        raise ValueError("No conclusive passing run. Inspect results.xml for discovery, filters and skipped cases.")
    return 0


def inspect_editor_log(path):
    """Report exception headers separately from NUnit. Keep only counts and first locations."""
    known = other = 0
    first_known = first_other = pending = None
    has_content = False
    try:
        with path.open(encoding="utf-8-sig", errors="replace") as stream:
            # Keep a single physical line from growing memory without bound (e.g. a payload dump).
            for number, line in enumerate(iter(lambda: stream.readline(65536), ""), 1):
                if not line.endswith("\n"):
                    while True:
                        tail = stream.readline(65536)
                        if not tail or tail.endswith("\n"):
                            break
                has_content = has_content or bool(line.strip())
                if pending:
                    frame = line.lstrip()
                    if frame.startswith("at "):
                        if frame.startswith((PIPELINE_SCAN + " ", PIPELINE_SCAN + "(")):
                            first_known = first_known or pending[0]
                            known += 1
                            pending = None
                        continue
                    first_other = first_other or pending
                    other += 1
                    pending = None
                if "Exception:" not in line:
                    continue
                match = EXCEPTION_HEADER.match(line)
                if not match:
                    continue
                kind = match.group(1)
                # Only the known message AND its own stack identify this Pipeline issue.
                if kind in ("ExecutionEngineException", "System.ExecutionEngineException") and \
                        line[match.end():].lstrip().startswith("String conversion error"):
                    pending = (number, kind)
                else:
                    first_other = first_other or (number, kind)
                    other += 1
    except OSError as exc:
        print("WARNING: Editor.log unavailable: " + str(exc), file=sys.stderr)
        return False
    if not has_content:
        print("WARNING: Editor.log is empty.", file=sys.stderr)
        return False
    if pending:
        first_other = first_other or pending
        other += 1
    if known:
        print(f"WARNING: Editor.log known Pipeline string conversion exception x{known} "
              f"(first line {first_known}, ShouldScanForCodeReload).", file=sys.stderr)
    if other:
        print(f"WARNING: Editor.log other exceptions x{other} "
              f"(first line {first_other[0]}, {first_other[1]}).", file=sys.stderr)
    if not (known or other):
        print("Editor.log: no exception headers found.")
    return not (known or other)


def clone_directories(source):
    prefix = source.name + "_clone_"
    return sorted(path for path in source.parent.iterdir()
                  if path.name.startswith(prefix) and re.fullmatch(r"[0-9]+", path.name[len(prefix):])
                  and path.is_dir())


def parrelsync_clones(source):
    if (source / ".clone").is_file() or not (source / "Assets").is_dir():
        raise ValueError("--parrelsync requires the original Unity project as --project.")
    return [path for path in clone_directories(source)
            if (path / ".clone").is_file()
            and all((path / folder).resolve() == (source / folder).resolve()
                    for folder in ("Assets", "ProjectSettings"))
            and (path / "ProjectSettings/ProjectVersion.txt").is_file()]


def try_lock(path):
    # Closing the handle releases the OS lock, even on process exit. Never unlink it.
    stream = path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        stream.close()
        if exc.errno in (errno.EACCES, errno.EAGAIN):
            return None
        raise
    return stream


def editor_is_open(lockfile):
    # A failed Unity batch compilation can leave Temp/UnityLockfile behind after exiting.
    try:
        if os.name == "nt":
            import _winapi
            try:
                handle = _winapi.CreateFile(str(lockfile), 0x80000000, 0, 0, 3, 0, 0)
            except OSError as exc:
                if exc.winerror in (32, 33):  # Sharing or lock violation from the live Editor.
                    return True
                raise
            _winapi.CloseHandle(handle)
        else:
            import fcntl
            with lockfile.open("r+b") as stream:
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.lockf(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except (BlockingIOError, PermissionError):
                    return True
    except FileNotFoundError:
        pass
    return False


def create_clone(source, args, existing):
    method = "ParrelSync.ClonesManager.CreateCloneFromCurrent"
    if editor_is_open(source / "Temp/UnityLockfile"):
        cli = shutil.which("unity-mcp")
        if cli:
            command = [cli]
        else:
            path_file = source / ".unity-tools/mcp-uv-path.txt"
            uv_dir = path_file.read_text(encoding="utf-8-sig").strip() if path_file.is_file() else ""
            uvx = (shutil.which("uvx", path=uv_dir) if uv_dir else None) or shutil.which("uvx")
            if not uvx:
                raise ValueError("Creating a clone from the open Editor needs a connected Editor and unity-mcp. "
                                 "See the UnityMCP README for CLI setup, or create the clone in Clones Manager.")
            # Reuse the same pinned CLI from the local MCP cache without installing a global tool.
            command = [uvx, "--offline", "--python", "3.12", "--from", "mcpforunityserver==10.3.0", "unity-mcp"]
        # MCP for Unity identifies an Editor by the SHA-1 of Application.dataPath.
        assets = (source / "Assets").as_posix()
        instance = hashlib.sha1(assets.encode("utf-8")).hexdigest()[:16]
        names = ", ".join(json.dumps(p.name) for p in existing)
        code = ('if (UnityEngine.Application.dataPath != ' + json.dumps(assets) + ') '
                'throw new System.InvalidOperationException("Unexpected Editor project"); '
                'var known = new string[] {' + names + '}; '
                'foreach (var path in ParrelSync.ClonesManager.GetCloneProjectsPath()) '
                'if (System.Array.IndexOf(known, System.IO.Path.GetFileName(path)) < 0) return path; '
                'var clone = ' + method + '(); '
                'if (clone == null) throw new System.InvalidOperationException("ParrelSync could not create '
                'another clone. Check the plugin limit and Editor log."); return clone.projectPath;')
        command.extend(["--host", "127.0.0.1", "--instance", instance, "--timeout", str(args.timeout),
                        "--format", "json", "code", "execute", code])
        reply = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace",
                               timeout=args.timeout + 10)
        # Some CLI versions append a human-readable line to the JSON response.
        try:
            response, _ = json.JSONDecoder().raw_decode(reply.stdout.lstrip())
            result = response.get("result", response)
        except (ValueError, AttributeError):
            result = {}
        if reply.returncode or not isinstance(result, dict) or result.get("success") is not True:
            raise ValueError("Could not create a ParrelSync clone in the open Editor. Check the package and "
                             "the local MCP connection for {}. If the CLI is missing from the local cache, "
                             "see the UnityMCP README or use Clones Manager. {}"
                             .format(source, (reply.stdout + reply.stderr).strip()))
    else:
        parent = args.output.resolve() if args.output else source / "Logs/unity-develop-tool"
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix="create-clone-", suffix=".log", dir=str(parent), delete=False) as log:
            log_path = log.name
        print("Creating ParrelSync clone | " + log_path, flush=True)
        result = subprocess.run([str(args.editor.resolve()), "-batchmode", "-nographics", "-forgetProjectPath",
                                 "-projectPath", str(source), "-executeMethod", method, "-quit",
                                 "-logFile", log_path], timeout=args.timeout)
        if result.returncode:
            raise ValueError("ParrelSync clone creation failed. Check that ParrelSync is installed in {}. "
                             "See {}".format(source, log_path))
        return log_path


def package_config(project, name):
    path = project / "Packages" / name
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None
    except ValueError as exc:
        raise ValueError("Invalid package JSON: " + str(path)) from exc
    if not isinstance(data, dict) or not isinstance(data.get("dependencies", {}), dict):
        raise ValueError("Expected a package configuration object in " + str(path))
    return data


def package_differences(source, clone):
    differences = []
    for name in ("manifest.json", "packages-lock.json"):
        original = package_config(source, name)
        copy = package_config(clone, name)
        if original == copy:
            continue
        if original is None or copy is None:
            missing = source if original is None else clone
            differences.append(f"{name} missing in {missing}")
            continue
        old, new = original.get("dependencies", {}), copy.get("dependencies", {})
        keys = sorted(k for k in old.keys() | new.keys() if k not in old or k not in new or old[k] != new[k])
        settings = sorted(k for k in original.keys() | copy.keys()
                          if k != "dependencies" and (k not in original or k not in copy or original[k] != copy[k]))
        differences.append(name + ": " + ", ".join(keys + settings or ["dependencies"]))
    if not differences:
        # This small package has shipped code updates without a package version bump.
        original, copy = source / BOOTSTRAP_PACKAGE, clone / BOOTSTRAP_PACKAGE
        def files(folder):
            return {path.relative_to(folder) for path in folder.rglob("*")
                    if path.is_file() and path.suffix != ".meta"}
        original_files, copy_files = files(original), files(copy)
        changed = original_files ^ copy_files
        changed.update(path for path in original_files & copy_files
                       if (original / path).read_bytes() != (copy / path).read_bytes())
        if changed:
            differences.append(BOOTSTRAP_PACKAGE + ": " + ", ".join(path.as_posix() for path in sorted(changed)))
    return differences


def reserve_idle(source, clones):
    stale = []
    for clone in clones:
        editor_lock = clone / "Temp/UnityLockfile"
        if editor_is_open(editor_lock):
            continue
        reservation = try_lock(clone / ".unity-test.lock")
        if reservation is None:
            continue
        try:
            if not editor_is_open(editor_lock):
                try:
                    differences = package_differences(source, clone)
                except (OSError, ValueError) as exc:
                    differences = [str(exc)]
                if not differences:
                    return clone, reservation
                stale.append(f"{clone}: " + "; ".join(differences))
        except BaseException:
            reservation.close()
            raise
        reservation.close()
    if stale:
        raise ValueError("Synchronize Packages in ParrelSync Clones Manager before testing:\n" + "\n".join(stale))
    return None


def allocate_clone(source, args):
    # Serialize native clone numbering and the first claim, never the test itself.
    lock = source / ".unity-tools/parrelsync-create.lock"
    lock.parent.mkdir(exist_ok=True)
    deadline = time.monotonic() + args.timeout
    allocator = try_lock(lock)
    while allocator is None:
        if time.monotonic() >= deadline:
            raise ValueError("Timed out acquiring the ParrelSync allocation lock in " + str(source))
        time.sleep(0.1)
        allocator = try_lock(lock)
    with allocator:
        while True:
            existing = parrelsync_clones(source)
            reserved = reserve_idle(source, existing)
            if reserved:
                return reserved
            unfinished = set(clone_directories(source)).difference(existing)
            if unfinished:
                raise ValueError("No usable free clone. Inspect the incomplete ParrelSync directories in "
                                 "Clones Manager: " + ", ".join(map(str, sorted(unfinished))))
            log = create_clone(source, args, existing)
            # An older, busy clone cannot establish that the new one's links are ready.
            ready_deadline = time.monotonic() + min(10, args.timeout)
            while not set(parrelsync_clones(source)).difference(existing):
                if time.monotonic() >= ready_deadline:
                    raise ValueError("No new linked ParrelSync clone in {}. Check the plugin limit and {}."
                                     .format(source, log or "the Editor log"))
                time.sleep(0.1)
            # Re-scan under the allocation lock in case a pinned caller claimed the new clone.


@contextmanager
def test_project(project, args):
    if (project / ".clone").is_file():
        original = re.fullmatch(r"(.+)_clone_[0-9]+", project.name)
        if (args.parrelsync or not original
                or project not in parrelsync_clones(project.with_name(original.group(1)))):
            raise ValueError("Expected a ParrelSync clone linked to its original project: " + str(project))
        deadline = time.monotonic() + args.clone_wait
        source = project.with_name(original.group(1))
        reserved = reserve_idle(source, [project])
        while reserved is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError("Specified ParrelSync clone is busy: {}. Pass the original project "
                                 "for automatic allocation or use --clone-wait.".format(project))
            time.sleep(min(0.25, remaining))
            reserved = reserve_idle(source, [project])
    else:
        if args.parrelsync is False:
            raise ValueError("--direct on a standalone project is no longer supported. Use Play in the main "
                             "Editor or omit --direct to create or reuse its ParrelSync clone.")
        reserved = allocate_clone(project, args)
    clone, reservation = reserved
    with reservation:
        yield clone


def run_tests(args, project, version):
    editor = args.editor.resolve()
    parent = args.output.resolve() if args.output else project / "Logs/unity-develop-tool"
    parent.mkdir(parents=True, exist_ok=True)
    evidence = Path(tempfile.mkdtemp(prefix=args.platform + "-", dir=str(parent)))
    log = evidence / "Editor.log"
    result = evidence / "results.xml"
    cmd = [str(editor), "-batchmode", "-forgetProjectPath", "-projectPath", str(project),
           "-runTests", "-testPlatform", args.platform, "-testResults", str(result), "-logFile", str(log)]
    if args.filter:
        cmd.extend(["-testFilter", args.filter])
    if args.assembly:
        cmd.extend(["-assemblyNames", ";".join(args.assembly)])
    if args.nographics:
        cmd.append("-nographics")
    print("Unity {} | {} | {}".format(version, args.platform, project), flush=True)
    print("Evidence: " + str(evidence), flush=True)
    process = subprocess.run(cmd, timeout=args.timeout)
    log_ok = inspect_editor_log(log)
    if not result.is_file():
        raise ValueError("Unity exited {} with no result XML. Check the editor log, test package, "
                         "license, compilation and whether this project is already open.".format(process.returncode))
    verdict = inspect_xml(result, args.assembly)
    if verdict == 0 and process.returncode:
        raise ValueError("Unity exited {} despite a passing XML. Check Editor.log.".format(process.returncode))
    if verdict == 0 and args.strict_log and not log_ok:
        raise ValueError("--strict-log requires a readable, nonempty Editor.log without exception headers.")
    return verdict


def run(args):
    if args.timeout <= 0 or args.clone_wait < 0:
        raise ValueError("Use a positive --timeout and a nonnegative --clone-wait (seconds).")
    source = args.project.resolve()
    version = check_editor(source, args.editor.resolve())
    with test_project(source, args) as project:
        return run_tests(args, project, version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True,
                        help="Original project (reuse an idle ParrelSync clone or create another), or a specific clone")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--parrelsync", dest="parrelsync", action="store_true",
                        help="Select an idle clone from the original --project (default for original projects)")
    target.add_argument("--direct", dest="parrelsync", action="store_false",
                        help=argparse.SUPPRESS)
    parser.set_defaults(parrelsync=None)
    parser.add_argument("--clone-wait", type=int, default=0, metavar="SECONDS",
                        help="Only for a specific clone: seconds to wait if busy (default: fail immediately). "
                             "An original project automatically grows its clone pool.")
    parser.add_argument("--editor", type=Path, required=True, help="Unity executable matching ProjectVersion.txt")
    parser.add_argument("--platform", required=True, choices=("EditMode", "PlayMode"))
    parser.add_argument("--filter", help="Unity Test Framework testFilter expression")
    parser.add_argument("--assembly", type=assembly_name, action="append", default=[], metavar="NAME",
                        help="Only run selected test assemblies; require a passed case in each. Repeat to select several.")
    parser.add_argument("--output", type=Path, help="Parent for a new log/XML folder per run (default: project Logs/)")
    parser.add_argument("--timeout", type=int, default=900, help="Time limit in seconds")
    parser.add_argument("--nographics", action="store_true", help="Use for tests which do not require a graphics device")
    parser.add_argument("--strict-log", action="store_true",
                        help="Exit 2 on exception headers or unavailable Editor.log even when NUnit passes.")
    try:
        return run(parser.parse_args())
    except (OSError, ValueError, ET.ParseError, subprocess.TimeoutExpired) as exc:
        print("unity-test: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
