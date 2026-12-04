"""Convert an exported UTF-8 table into a Unity JsonUtility-compatible row wrapper."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import sys
import tempfile


def convert(source, field_row, override, exclude, legacy_kt=False):
    with source.open(encoding="utf-8-sig", newline="") as stream:
        table = [row for row in csv.reader(stream, delimiter="\t", strict=True) if any(c.strip() for c in row)]
    if field_row < 2 or len(table) < field_row:
        raise ValueError("Missing metadata or field row (1-based, empty rows excluded).")
    name = table[0][0].strip()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        raise ValueError("Invalid table name in metadata.")
    kind = override or ((table[0][2].strip() if len(table[0]) > 2 else "") or "KT")
    if kind not in ("KT", "IT", "AT"):
        raise ValueError("Unknown table kind " + kind)
    if legacy_kt and kind != "KT":
        raise ValueError("--legacy-kt applies only to KT tables.")
    headers = [field.strip() for field in table[field_row - 1]]
    if len(headers) != len(set(headers)) or any(not key for key in headers):
        raise ValueError("Field names must be unique and nonempty.")
    if exclude.difference(headers):
        raise ValueError("Unknown excluded fields: " + ", ".join(sorted(exclude.difference(headers))))
    if kind != "IT" and headers[0] in exclude:
        raise ValueError("The key field must be retained.")
    if kind == "AT" and len(headers) < 3:
        raise ValueError("AT requires key, at least one resource column and final note column.")
    first = 0 if kind == "IT" else 1
    last = len(headers) - (1 if kind == "AT" else 0)
    columns = [i for i in range(first, last) if headers[i] not in exclude]
    if not columns:
        raise ValueError("Retain at least one value field.")
    rows = []
    seen = set()
    for index, row in enumerate(table[field_row:], field_row + 1):
        if len(row) > len(headers):
            raise ValueError("Extra column at record " + str(index))
        row = row + [""] * (len(headers) - len(row))
        key = "" if kind == "IT" else row[0].strip()
        values = [row[i] for i in columns]
        if legacy_kt:
            values = [value.strip() for value in values]
            if not key or not any(values):
                continue
        if kind == "IT" and not any(values):
            continue
        if kind != "IT":
            if not key or key in seen:
                raise ValueError("Empty or duplicate key at record {}: {!r}".format(index, key))
            seen.add(key)
        note = row[-1] if kind == "AT" and headers[-1] not in exclude else ""
        rows.append({"key":key, "values":values, "note":note})
    return {"name":name, "kind":kind, "fields":[headers[c] for c in columns], "rows":rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--out", type=Path, help="Output JSON; omit for validation and a row count only")
    ap.add_argument("--field-row", type=int, default=3)
    ap.add_argument("--kind", choices=("KT","IT","AT"))
    ap.add_argument("--exclude", action="append", default=[], help="Omit a named field; repeatable")
    ap.add_argument("--legacy-kt", action="store_true", help="Trim KT values and skip rows without a key or any retained value")
    args = ap.parse_args()
    try:
        data = convert(args.input, args.field_row, args.kind, set(args.exclude), args.legacy_kt)
        if args.out:
            if args.input.resolve() == args.out.resolve() or args.out.suffix.lower() != ".json":
                raise ValueError("Select a separate .json output.")
            payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=args.out.parent, delete=False) as handle:
                temp = Path(handle.name)
            try:
                temp.write_text(payload, encoding="utf-8")
                os.replace(temp, args.out)
            finally:
                temp.unlink(missing_ok=True)
        print("{} {}: {} rows".format(data["name"], data["kind"], len(data["rows"])))
        return 0
    except (OSError, ValueError, csv.Error) as error:
        ap.exit(2, str(error) + "\n")


if __name__ == "__main__":
    sys.exit(main())
