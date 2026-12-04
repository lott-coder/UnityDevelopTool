"""Record known-good files from an immutable previous release for installer upgrades."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parents[2]


def fingerprint(content):
    return hashlib.sha256(content.replace(b"\r\n", b"\n")).hexdigest()


def generate(previous, check):
    previous = previous.resolve(strict=True)
    if (previous == ROOT or previous.name.casefold() == "unitydeveloptool~"
            or not (previous / "Install-Codex.py").is_file() or (previous / "Assets").is_dir()):
        raise ValueError("Select a separate, unmodified previous release directory.")
    installer = runpy.run_path(str(ROOT / "Install-Codex.py"))
    destination = ROOT / installer["HISTORY_FILE"]
    current = destination.read_bytes()
    old_manifest = previous / installer["HISTORY_FILE"]
    files = {}
    guidance = set()
    for data in [current] + ([old_manifest.read_bytes()] if old_manifest.exists() else []):
        history = json.loads(data)
        guidance.update(history["guidance"])
        for key, values in history["files"].items():
            files.setdefault(key, set()).update(values)

    template = "AI工具链/Codex/project-guidance.md"
    old_template = (previous / template).read_text(encoding="utf-8-sig")
    begin, end = installer["BEGIN"], installer["END"]
    if old_template.count(begin) != 1 or old_template.count(end) != 1 or old_template.index(begin) > old_template.index(end):
        raise ValueError("Invalid guidance markers in the previous release.")
    block = old_template[old_template.index(begin):old_template.index(end) + len(end)]
    guidance.update((fingerprint(block.encode()), fingerprint(old_template.strip().encode())))

    for src, key in installer["standalone_keys"](installer["distribution"]()).items():
        old = previous / src.relative_to(ROOT)
        if src == destination or key == template or not old.is_file():
            continue
        original = old.read_bytes()
        if original != src.read_bytes():
            files.setdefault(key, set()).add(fingerprint(original))

    def serialized():
        result = {"files": {key: sorted(values) for key, values in files.items()}, "guidance": sorted(guidance)}
        return (json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()

    result = serialized()
    if old_manifest.is_file():
        old_bytes = old_manifest.read_bytes()
        if old_bytes != result:
            files.setdefault(installer["HISTORY_FILE"], set()).add(fingerprint(old_bytes))
            result = serialized()
    if current == result:
        print("Upgrade history is current.")
        return 0
    if check:
        print("Upgrade history needs generation: " + str(destination), file=sys.stderr)
        return 1
    from archive_store import publish
    publish(destination, result)
    print("Updated " + str(destination))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True, type=Path, help="Standard release snapshot from before these edits")
    parser.add_argument("--check", action="store_true", help="Report missing fingerprints without writing")
    args = parser.parse_args()
    try:
        sys.exit(generate(args.previous, args.check))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + "\n")
