"""Module entries keep their original URLs and link to independently maintained topics."""
import re

from archive_markdown import DeltaError, SPEC_EDIT, chunks, headings, merge_knowledge, merge_spec, rule_positions
from archive_store import digest, encoded_json, label


MARKER = "<!-- archive-topics -->"
KNOWLEDGE_EDIT = re.compile(r"(UPSERT|REMOVED)\s+(.+)")
LINK_DESTINATION = re.compile(
    r"(?<!`)(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`)|"
    r"(?P<prefix>(?<!\\)\]\([ \t]*|^ {0,3}\[[^\]]+\]:[ \t]*)"
    r"(?P<target><[^<>\n]*>|(?:\\.|[^\s()<>\\]|\([^()\n]*\))+)")


def moved_topic_content(text):
    """Keep destinations relative to the old module location when moving down one directory."""
    def rebase(match):
        target = match["target"]
        if not target:
            return match[0]
        path = target.strip("<>")
        if not path or path.startswith(("/", "#", "?")) or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", path):
            return match[0]
        prefix = match["prefix"]
        return prefix + ("<../" + target[1:] if target.startswith("<") else "../" + target)

    parts = []
    end = 0
    for offset, line in headings(text, r"(?! {4}|\t).*"):
        parts.extend((text[end:offset], LINK_DESTINATION.sub(rebase, line[0])))
        end = offset + len(line[0])
    return "".join(parts) + text[end:]


def topic_pages(tx, layer, module):
    """Return indexed topic paths, or None for a single-page module."""
    entry = f"{layer}/{module}.md"
    index = tx.text(entry)
    if not headings(index, re.escape(MARKER)):
        return None
    links = headings(index, r"- \[[^\]]+\]\(([^)]+)\)")
    pages = {}
    for _, match in links:
        target = match[1]
        name = target[len(module)+1:-3]
        if target != f"{module}/{name}.md":
            raise DeltaError(f"Invalid topic link in {entry}: {target}")
        label(name, "topic")
        if name.casefold() in pages:
            raise DeltaError(f"Duplicate topic in {entry}: {name}")
        path = f"{layer}/{target}"
        if tx.read(path) is None:
            raise DeltaError(f"{entry} links to a missing topic: {path}")
        pages[name.casefold()] = path
    if not pages:
        raise DeltaError(f"Missing topic links in {entry}")
    return pages


def module_baseline(tx, layer, module):
    entry = f"{layer}/{module}.md"
    pages = topic_pages(tx, layer, module)
    if pages is None:
        return digest(tx.read(entry))
    # A changed link, filename or page body invalidates an older module-wide plan.
    paths = [entry, *sorted(pages.values())]
    return digest(encoded_json([[path, digest(tx.read(path))] for path in paths]))


def merge_documents(tx, layer, module, delta, version, day, default_topic):
    entry = f"{layer}/{module}.md"
    original = tx.text(entry)
    pages = topic_pages(tx, layer, module)
    _, edits = chunks(delta, r"##\s+(.+)")
    is_spec = layer == "spec"

    def merge(current, update):
        if is_spec:
            return merge_spec(current, update, module, version, day)
        return merge_knowledge(current, update, module)

    if pages is None and not any(m[1].startswith("TOPIC ") for m, _ in edits):
        return {entry: merge(original, delta)}

    index = original
    contents = {}
    changed = {}

    def add_topic(name):
        nonlocal index
        label(name, "topic")
        path = f"{layer}/{module}/{name}.md"
        if name.casefold() in pages:
            if pages[name.casefold()] != path:
                raise DeltaError("Use the existing topic spelling: " + pages[name.casefold()])
        else:
            if tx.read(path) is not None:
                raise DeltaError("Unindexed topic already exists: " + path)
            pages[name.casefold()] = path
            index = index.rstrip() + f"\n\n- [{name}]({module}/{name}.md)\n"
            contents[path] = ""
        return path

    promoting = pages is None and bool(original)
    if pages is None:
        pages = {}
        title = "规格" if is_spec else "知识"
        index = f"# {module} 模块{title}\n\n{MARKER}\n"
        if original:
            previous = add_topic("general")
            contents[previous] = moved_topic_content(original)
            changed[previous] = contents[previous]
    else:
        contents = {path: tx.text(path) for path in pages.values()}

    owners = {}
    for path, current in contents.items():
        keys = rule_positions(current) if is_spec else [m[1].strip() for _, m in headings(current, r"##\s+(.+)")]
        for key in keys:
            if key in owners:
                raise DeltaError(f"Duplicate {key} in {owners[key]} and {path}")
            owners[key] = path

    groups = {}
    selected = None
    seen = set()
    pending_topic = False
    for heading, block in edits:
        header = heading[1]
        if header.startswith("TOPIC "):
            if pending_topic or block.partition("\n")[2].strip():
                raise DeltaError("TOPIC must be followed by a rule or knowledge edit")
            selected = label(header[6:].strip(), "topic")
            pending_topic = True
            continue
        pending_topic = False
        match = (SPEC_EDIT if is_spec else KNOWLEDGE_EDIT).fullmatch(header)
        if not match:
            raise DeltaError("Invalid topic edit: " + header)
        key = match[2].strip()
        if key in seen:
            raise DeltaError("Repeated edit in module: " + key)
        seen.add(key)
        path = owners.get(key)
        if selected is not None:
            requested = add_topic(selected)
            if path and path != requested:
                if not promoting or match[1] not in ("MODIFIED", "UPSERT"):
                    raise DeltaError(f"{key} belongs to {path}")
                # The first split can file an existing entry under its newly named topic.
                groups.setdefault(path, []).append(f"## REMOVED {key}\n")
                if is_spec:
                    block = re.sub(r"^##\s+MODIFIED", "## ADDED", block, count=1)
            path = requested
        if path is None:
            path = add_topic(default_topic)
        groups.setdefault(path, []).append(block)
    if pending_topic or not groups:
        raise DeltaError("TOPIC must be followed by a rule or knowledge edit")
    for path, blocks in groups.items():
        current = contents[path] or "# " + path.rsplit("/", 1)[1][:-3] + "\n"
        changed[path] = merge(current, "\n".join(blocks))
    if promoting and previous in groups and len(pages) > 1:
        remainder = changed[previous]
        if not re.sub(r"(?m)^(?:# [^\n]*|> 最后归档[：:][^\n]*)$", "", remainder).strip():
            del changed[previous]
            index = index.replace(f"\n- [general]({module}/general.md)\n", "\n").rstrip() + "\n"
    if index != original:
        changed[entry] = index
    return changed
