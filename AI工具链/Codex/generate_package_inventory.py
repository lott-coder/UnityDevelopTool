"""Build the offline inventory from the same SHA-256-verified archives used by install."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import mcp_install

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "脚手架/UnityCLI"))
import pipeline_install


def inventory(module):
    files = {}
    for name, data in mcp_install.embedded_files(module.PACKAGE, module.package_bytes()):
        key = name.as_posix()
        if key in files:
            raise ValueError("Duplicate package member: " + key)
        files[key] = hashlib.sha256(data).hexdigest()
    return {"version": module.VERSION, "archive": module.SHA256, "files": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the inventory without writing it")
    args = parser.parse_args()
    entries = {m.PACKAGE: inventory(m) for m in (mcp_install, pipeline_install)}
    data = json.dumps(entries, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    dest = Path(__file__).parent / mcp_install.INVENTORY
    if dest.is_file() and dest.read_text(encoding="utf-8") == data:
        return 0
    if args.check:
        print("Embedded package inventory is out of date.", file=sys.stderr)
        return 1
    dest.write_bytes(data.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
