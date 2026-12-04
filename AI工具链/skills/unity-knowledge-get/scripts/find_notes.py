"""Look up project notes and team-selected text sources without writing files."""
import argparse
import os
from pathlib import Path
import sys


NOTE_TYPES = (".md", ".txt")


def read_note(note):
    data = note.read_bytes()
    if note.suffix.lower() == ".txt":
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            return data.decode("utf-16")
        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return data.decode("gb18030")
    return data.decode("utf-8-sig")


def label(note, root):
    if note.drive.lower() != root.drive.lower():
        return note.as_posix()
    return Path(os.path.relpath(note, root)).as_posix()


def selected_notes(sources):
    for source in sources:
        if source.is_file():
            yield source
        else:
            for note in sorted(path for path in source.rglob("*") if path.suffix.lower() in NOTE_TYPES):
                if note.is_file() and source in note.resolve().parents:
                    yield note


def lookup(root, query, exact, history, limit, sources=()):
    root = root.resolve(strict=True)
    sources = [(root / value).resolve(strict=True) for value in sources]
    for source in sources:
        if not source.is_dir() and not (source.is_file() and source.suffix.lower() in NOTE_TYPES):
            raise ValueError("Select a team notes directory or a .md/.txt file: " + str(source))
    if exact is not None:
        note = (root / exact).resolve(strict=True)
        if root not in note.parents and not any(source == note or source in note.parents for source in sources):
            raise ValueError("File outside the project. Select its team source with --source.")
        if note.suffix.lower() not in NOTE_TYPES or not note.is_file():
            raise ValueError("Select a .md or .txt file.")
        print(label(note, root))
        print(read_note(note))
        return 0

    if not query.strip() or limit <= 0:
        raise ValueError("Provide a nonempty search term and positive limit.")
    folders = ("spec", "knowledge", "docs", "规格", "知识库", "开发规范", "设计文档", "系统设计",
               ".unity-tools/开发规范", ".unity-tools/设计文档", ".unity-tools/系统设计")
    if history:
        folders += ("change", "变更档案", "AI工具链/归档/记录")
    archive = root
    if (root / ".unity-tools/LOCAL-ARCHIVE.md").is_file():
        archive = root / ".unity-tools"
        folders = (".unity-tools/spec", ".unity-tools/knowledge") + folders
        if history:
            folders += (".unity-tools/change",)
    def candidates():
        yield from selected_notes(sources)
        for folder in folders:
            for note in sorted((root / folder).rglob("*.md")):
                if root in note.resolve().parents and note.is_file():
                    yield note

    hits = 0
    seen = set()
    term = query.casefold()
    for note in candidates():
        resolved = note.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        relative = Path(label(note, root))
        parts = relative.parts
        if archive != root and parts[0] in ("spec", "knowledge", "change") and (archive / relative).is_file():
            continue
        if not history:
            if ({"workflow", "task-archive", "变更档案"}.intersection(parts)
                    or parts[0] == "change" or parts[:2] == (".unity-tools", "change")):
                continue
            if parts[:2] == ("docs", "knowledge") and (archive / relative.relative_to("docs")).is_file():
                continue
        for row, line in enumerate(read_note(note).splitlines(), 1):
            if term in line.casefold():
                print("{}:{}: {}".format(relative.as_posix(), row, line.strip()[:300]))
                hits += 1
                if hits == limit:
                    return 0
    return 0 if hits else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", type=Path, default=Path.cwd())
    lookup_mode = ap.add_mutually_exclusive_group(required=True)
    lookup_mode.add_argument("--query")
    lookup_mode.add_argument("--file")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--history", action="store_true")
    ap.add_argument("--source", action="append", default=[], metavar="PATH",
                    help="Team-selected .md/.txt file or directory, relative to the project or absolute (repeatable)")
    args = ap.parse_args()
    try:
        return lookup(args.project, args.query, args.file, args.history, args.limit, args.source)
    except (OSError, ValueError) as exc:
        print("Lookup error: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
