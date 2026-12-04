"""Plan workstation-only VCS exclusions before publishing a Unity tool install."""
from contextlib import closing
from pathlib import Path
import fnmatch
import os
import re
import sqlite3
import subprocess


SVN_NAMES = (".agents", ".codex", ".unity-tools", "AGENTS.override.md", "UnityDevelopTool~")
SVN_DEFAULTS = "*.o *.lo *.la *.al .libs *.so *.so.[0-9]* *.a *.pyc *.pyo __pycache__ *.rej *~ #*# .#* .*.swp .DS_Store"


def svn_ignore_bytes(old, names):
    # Edit the active value in place, including continued lines; retain comments and other sections.
    data = old or b""
    nl = b"\r\n" if b"\r\n" in data else b"\n"
    offset = 3 if data.startswith(b"\xef\xbb\xbf") else 0
    section = re.search(rb"(?im)^\[miscellany\][ \t]*\r?$", data[offset:])
    if section:
        start = offset + section.end()
        following = re.search(rb"(?m)^\[", data[start:])
        end = start + following.start() if following else len(data)
        body = data[start:end]
        setting = re.search(rb"(?im)^global-ignores[ \t]*[=:][ \t]*([^\r\n]*(?:\r?\n[ \t]+[^#;\s][^\r\n]*)*)", body)
        if setting:
            globs = setting[1].decode("utf-8").split()
            missing = [name for name in names if not any(fnmatch.fnmatchcase(name, g) for g in globs)]
            pos = start + setting.end()
            return data[:pos] + ((" " + " ".join(missing)).encode() if missing else b"") + data[pos:]
    else:
        end = len(data)
    prefix = b"" if end == 0 or data[:end].endswith(b"\n") else nl
    if not section:
        prefix += b"[miscellany]" + nl
    value = SVN_DEFAULTS + " " + " ".join(n for n in names if not any(fnmatch.fnmatchcase(n, g) for g in SVN_DEFAULTS.split()))
    return data[:end] + prefix + b"global-ignores = " + value.encode() + nl + data[end:]


def svn_plan(project, root, paths):
    # TortoiseSVN installations need not include svn.exe. Open the WC index read-only.
    db = root / ".svn/wc.db"
    try:
        names = list(SVN_NAMES)
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            def tracked(rel):
                path = (project/rel).relative_to(root).as_posix()
                return conn.execute("SELECT 1 FROM nodes WHERE local_relpath = ? COLLATE NOCASE LIMIT 1", (path,)).fetchone()
            for path in sorted(paths):
                if tracked(path):
                    raise ValueError("SVN already versions a local tool path: " + path)
                # A tracked discovery directory is traversed even when its own name is ignored.
                if path.startswith("Packages/") or ("/" in path and tracked(path.split("/")[0])):
                    names.append(Path(path).name)
    except sqlite3.Error as exc:
        raise ValueError("Cannot check SVN working copy " + str(db) + ": " + str(exc)) from exc
    directory = Path(os.environ["APPDATA"])/"Subversion" if os.name == "nt" else Path.home()/".subversion"
    config = directory/"config"
    old = config.read_bytes() if config.exists() else None
    return config, svn_ignore_bytes(old, names), old


def git(project, *args, data=None):
    result = subprocess.run(["git", "-C", str(project), *args], input=data, capture_output=True)
    if result.returncode:
        raise ValueError("Git: " + os.fsdecode(result.stderr).strip())
    return result.stdout


def git_plan(project, paths):
    tracked = git(project, "--literal-pathspecs", "ls-files", "-z", "--", *paths)
    if tracked:
        raise ValueError("Git already tracks a local tool path: " + os.fsdecode(tracked.split(b"\0")[0]))
    prefix = git(project, "rev-parse", "--show-prefix").rstrip(b"\r\n").decode("utf-8")
    exclude = project/os.fsdecode(git(project, "rev-parse", "--git-path", "info/exclude").rstrip(b"\r\n"))
    old = exclude.read_bytes() if exclude.exists() else None
    data = old or b""
    lines = set(data.splitlines())
    for path in paths:
        literal = re.sub(r"([\\*?\[\] ])", r"\\\1", prefix + path)
        rule = ("/" + literal).encode()
        if rule not in lines:
            if data and not data.endswith(b"\n"):
                data += b"\n"
            data += rule + b"\n"
    return exclude.resolve(), data, old


def local_exclusions(project, sources, package_paths=()):
    paths = {"AGENTS.override.md", ".unity-tools", "UnityDevelopTool~"}
    paths.update(package_paths)
    for rel in sources:
        if rel.startswith(".agents/skills/"):
            paths.add("/".join(rel.split("/")[:3]))
        elif rel.startswith(".codex/agents/"):
            paths.add(rel)
    plans = []
    parents = (project, *project.parents)
    if any((p/".git").exists() for p in parents):
        plans.append(git_plan(project, sorted(paths)))
    svn = next((p for p in parents if (p/".svn").is_dir()), None)
    if svn:
        plans.append(svn_plan(project, svn, paths))
    return [plan for plan in plans if plan[1] != plan[2]]


def verify_git_exclusions(project, files):
    if not any((p/".git").exists() for p in (project, *project.parents)):
        return
    names = {rel.encode("utf-8") for rel in files}
    result = subprocess.run(["git", "-C", str(project), "check-ignore", "-z", "--stdin"],
                            input=b"\0".join(names) + b"\0", capture_output=True)
    if result.returncode not in (0, 1):
        raise ValueError("Git check-ignore: " + os.fsdecode(result.stderr).strip())
    visible = names.difference(result.stdout.split(b"\0"))
    if visible:
        raise ValueError("Git ignore rules leave a local tool path visible: " + min(visible).decode())
