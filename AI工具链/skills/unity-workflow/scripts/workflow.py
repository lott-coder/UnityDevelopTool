"""Read-only helpers for the optional Unity workflow materials (Python 3.8+)."""

import argparse
import json
import sys
import subprocess
from pathlib import Path


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON property: {key!r}")
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"),
                          object_pairs_hook=reject_duplicate_keys)
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def fields(value, names, label):
    if not isinstance(value, dict) or set(value) != set(names):
        raise ValueError(f"{label}: expected fields {', '.join(names)}")


def nonempty_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected non-blank text")


def check_rule(rule, label):
    fields(rule, ("rule", "scenarios"), label)
    nonempty_text(rule["rule"], f"{label}.rule")
    scenarios = rule["scenarios"]
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError(f"{label}.scenarios: expected at least one scenario")
    for index, scenario in enumerate(scenarios):
        name = f"{label}.scenarios[{index}]"
        fields(scenario, ("when", "then"), name)
        nonempty_text(scenario["when"], f"{name}.when")
        nonempty_text(scenario["then"], f"{name}.then")


def read_changes(directory):
    baseline = read_json(directory / "spec-before.json")
    changes = read_json(directory / "spec-delta.json")
    if not isinstance(baseline, dict) or not isinstance(changes, list):
        raise ValueError("expected an object in spec-before.json and an array in spec-delta.json")
    for key, rule in baseline.items():
        nonempty_text(key, "baseline ID")
        check_rule(rule, key)

    seen = set()
    result = []
    for index, change in enumerate(changes):
        label = f"spec-delta.json[{index}]"
        if not isinstance(change, dict) or change.get("op") not in ("add", "modify", "remove"):
            raise ValueError(f"{label}: expected add, modify or remove")
        op = change["op"]
        names = ("op", "id") if op == "remove" else ("op", "id", "rule", "scenarios")
        fields(change, names, label)
        key = change["id"]
        nonempty_text(key, f"{label}.id")
        if key in seen:
            raise ValueError(f"{label}: repeated change for {key!r}")
        seen.add(key)
        if op == "add" and key in baseline:
            raise ValueError(f"{label}: {key!r} already exists in baseline")
        if op != "add" and key not in baseline:
            raise ValueError(f"{label}: {key!r} does not exist in baseline")
        after = None
        if op != "remove":
            after = {"rule": change["rule"], "scenarios": change["scenarios"]}
            check_rule(after, label)
            if after == baseline.get(key):
                raise ValueError(f"{label}: modify leaves {key!r} unchanged")
        result.append((op, key, baseline.get(key), after))
    return result


def print_rule(prefix, rule):
    if rule is None:
        return
    print(f"{prefix} {rule['rule']}")
    for scenario in rule["scenarios"]:
        print(f"{prefix}   {scenario['when']} → {scenario['then']}")


def print_status(directory):
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"expected a task directory: {directory}")
    materials = []
    if directory.is_dir():
        materials = sorted(item.name for item in directory.iterdir() if item.is_file())
    print(f"Materials in {directory}:")
    for name in materials:
        print(f"  {name}")
    if not materials:
        print("  (no saved materials)")
    if directory.parent.name == "workflow":
        archive = directory.parent.parent / "task-archive" / (directory.name + ".md")
        if not archive.is_file():
            project = directory.parent.parent.parent
            archive_root = project / ".unity-tools" if (project/".unity-tools/LOCAL-ARCHIVE.md").is_file() else project
            index = archive_root / "change/versions.json"
            if index.is_file():
                receipt = read_json(index).get("tasks",{}).get(directory.name.casefold(),{})
                if receipt.get("path"):
                    archive = index.parent.parent / receipt["path"]
        print(f"Default archive: {archive} ({'found' if archive.is_file() else 'absent'})")


def main():
    argv = sys.argv[1:]
    home = Path(__file__).resolve().parents[3]
    engine = home / "归档/task.py" if home.name == "AI工具链" else home.parent / ".unity-tools/task.py"
    if "--run" not in argv:
        return subprocess.call([sys.executable, "-B", "-X", "utf8", str(engine), *argv])
    i = argv.index("--run")
    if i + 1 < len(argv):
        run = Path(argv[i+1]).resolve()
        if run.name == "_tmp" and run.parent.parent.name == "change":
            return subprocess.call([sys.executable, "-B", "-X", "utf8", str(engine), *argv[:i],
                                    "--project", str(run.parents[2]), "--module", run.parent.name, *argv[i+2:]])
    # Previous releases used offline JSON snapshots. Keep read-only inspection for unfinished old tasks.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("status", "validate", "spec-diff"))
    parser.add_argument("--run", required=True, type=Path, help="project docs/workflow/<task-id> directory")
    args = parser.parse_args()
    try:
        if args.operation == "status":
            print_status(args.run.resolve())
        else:
            changes = read_changes(args.run)
            print(f"Valid changes: {len(changes)}")
            if args.operation == "spec-diff":
                for op, key, before, after in changes:
                    print(f"[{op}] {key}")
                    print_rule("-", before)
                    print_rule("+", after)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
