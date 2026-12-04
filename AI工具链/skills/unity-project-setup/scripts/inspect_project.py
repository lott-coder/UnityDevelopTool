"""Describe a Unity checkout without opening it. Standard-library only."""
import argparse
import json
import os
from pathlib import Path
import re
import sys


def packages(root, name):
    path = root / "Packages" / name
    if not path.is_file():
        return None
    document = json.loads(path.read_text(encoding="utf-8-sig"))
    values = document.get("dependencies") if isinstance(document, dict) else None
    if not isinstance(values, dict):
        raise ValueError("Invalid dependencies in " + name)
    return values


def table_files(root, checkout, table_dirs):
    """List possible entry points without executing project scripts."""
    directories = [root / "Tables"]
    if checkout and root != checkout:
        directories.append(root.parent / "Tables")
    for value in table_dirs:
        directory = (root / value).resolve()
        if not directory.is_dir():
            raise ValueError("Missing table directory: " + str(directory))
        directories.append(directory)
    entries = []
    for directory in dict.fromkeys(directories):
        if directory.is_dir():
            for path in sorted(directory.iterdir()):
                if path.is_file() and path.suffix.lower() in (".conf", ".bat", ".cmd", ".ps1", ".sh", ".py", ".xlsm"):
                    if path.drive.lower() != root.drive.lower():
                        entries.append(path.as_posix())
                    else:
                        entries.append(Path(os.path.relpath(path, root)).as_posix())
    return entries


def version_text(value):
    # Local/Git package locators may carry private repository information. Show versions only.
    if not isinstance(value, str):
        return None
    return value if re.fullmatch(r"[0-9]+[0-9a-zA-Z.+-]*", value) else "(local or repository reference)"


def inspect(root, table_dirs=()):
    root = root.resolve()
    version_file = root / "ProjectSettings/ProjectVersion.txt"
    if not (root / "Assets").is_dir():
        raise ValueError("Missing Assets/ directory")
    match = re.search(r"^m_EditorVersion:\s*(\S+)", version_file.read_text(encoding="utf-8-sig"), re.M)
    if not match:
        raise ValueError("Missing editor version")
    manifest = packages(root, "manifest.json")
    lock = packages(root, "packages-lock.json")
    selected = {}
    relevant = {key for key in (manifest or {}) if not key.startswith("com.unity.modules.")}
    relevant.update(key for key in (lock or {}) if "mcp" in key or key in
                    ("com.unity.test-framework", "com.unity.inputsystem", "com.unity.addressables"))
    for key in sorted(relevant):
        entry = (lock or {}).get(key, {})
        selected[key] = {"declared": version_text((manifest or {}).get(key)),
                         "resolved": version_text(entry.get("version")) if isinstance(entry, dict) else None}
    settings = root / "ProjectSettings/EditorBuildSettings.asset"
    scenes = None
    if settings.is_file():
        raw = settings.read_text(encoding="utf-8-sig")
        scene_block = re.search(r"(?ms)^  m_Scenes:[ \t]*\r?\n(.*?)(?=^  m_\w+:|\Z)", raw)
        if scene_block:
            scenes = [p.strip().strip('"').strip("'") for p in re.findall(
                r"(?m)^[ \t]*-[ \t]+enabled:[ \t]*1[ \t]*\r?\n[ \t]+path:[ \t]*(.+)$", scene_block[1])]
        elif re.search(r"(?m)^  m_Scenes:\s*\[\]", raw):
            scenes = []
    checkout, vcs = next(((base, kind) for base in (root, *root.parents)
                          for kind in (".svn", ".git") if (base / kind).exists()), (None, None))
    files = [name for name in ("AGENTS.md", "AGENTS.override.md") if (root / name).is_file()]
    return {"editorVersion": match[1], "vcs": vcs, "enabledBuildSettingsScenes": scenes,
            "manifestPresent": manifest is not None, "lockPresent": lock is not None,
            "relevantPackages": selected,
            "projectFiles": files + table_files(root, checkout, table_dirs)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--table-dir", action="append", type=Path, default=[],
                        help="Also list scripts in this team's table directory (project-relative or absolute, repeatable)")
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.project, args.table_dir), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + "\n")
