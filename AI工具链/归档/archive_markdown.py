"""Apply original-style numbered Markdown rule deltas; merge knowledge by section."""
import re
import sys


class DeltaError(ValueError):
    pass


def headings(text, pattern):
    """Only ATX headings outside fenced examples are structural."""
    found = []
    fence = None
    offset = 0
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(\x60{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if marker:
            run, tail = marker.groups()
            if fence is None:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not tail.strip():
                fence = None
        elif fence is None:
            match = re.fullmatch(pattern, line.rstrip("\r\n"))
            if match:
                found.append((offset, match))
        offset += len(line)
    return found


def chunks(text, pattern):
    marks = headings(text, pattern)
    prefix = text[:marks[0][0]] if marks else text
    entries = [(m, text[pos:marks[i+1][0] if i+1 < len(marks) else len(text)])
               for i, (pos, m) in enumerate(marks)]
    return prefix, entries


STATE_CONTRACT = re.compile(r"幂等|去重|重复(?:领取|发放|发奖|发货|支付|扣款|扣费|结算)|持久化|跨重启|存档迁移")
VISUAL_RESULT = re.compile(
    r"(?:UI|HUD|界面|页面|面板|弹窗|按钮)\s*(?:显示|展示|提示|弹出|置灰|变灰|隐藏|关闭)"
    r"[^\n，,。；;、且并]{0,60}[。.!！]?", re.I)


def check_scenarios(block, module, rid, title):
    _, cases = chunks(block, r"###\s+场景\s*[:：]\s*(.+)")
    if not cases:
        raise DeltaError(rid + " requires at least one ### 场景: heading.")
    only_visual = bool(STATE_CONTRACT.search(title)) and not re.search(r"样式|文案|布局|动效", title)
    for match, scenario in cases:
        body = scenario.partition("\n")[2]
        when = re.search(r"(?:^|\s)[-*> \t]*当\s*[:：]?\s*([\s\S]*?)[，,。；;\s*-]+则\s*[:：]?\s*([\s\S]*)", body)
        if not match[1].strip() or not when or not all(t.strip(" \r\n\t-*>:：") for t in when.groups()):
            raise DeltaError(rid + " requires nonempty 当 and 则 in each scenario.")
        if only_visual and not VISUAL_RESULT.fullmatch(when.group(2).strip()):
            only_visual = False
    if only_visual:
        print(f"提示 {module}/{rid}：这条状态规则的场景只记录了界面反馈，可补充余额、写入次数或重启后读回值。",
              file=sys.stderr)


SPEC_EDIT = re.compile(r"(ADDED|MODIFIED|REMOVED)\s+(R[1-9]\d*)(?:(?:\s+|[：:])(.+))?")


def rule_positions(current):
    marks = headings(current, r"(#{1,3})\s+(.+)")
    rules = {}
    active_rule = None
    for offset, heading in marks:
        depth = len(heading[1])
        rule = re.match(r"(?:(?:ADDED|MODIFIED)\s+)?(R[1-9]\d*)(?:\s|[：:—-]|$)", heading[2]) if depth >= 2 else None
        if active_rule and (depth <= active_rule[2] or rule):
            active_rule[1] = offset
            active_rule = None
        if rule:
            if rule[1] in rules:
                raise DeltaError("Duplicate requirement in spec: " + rule[1])
            active_rule = [offset, len(current), depth]
            rules[rule[1]] = active_rule
    return rules


def merge_spec(current, delta, module, version, day):
    rules = rule_positions(current)
    replacements = []
    additions = []
    _, edits = chunks(delta, r"##\s+(.+)")
    if not edits:
        raise DeltaError("Expected ## ADDED/MODIFIED/REMOVED Rn — title.")
    touched = set()
    for heading, block in edits:
        match = SPEC_EDIT.fullmatch(heading[1])
        if not match:
            raise DeltaError("Invalid delta heading: " + heading[1])
        op, rid, title = match.groups()
        if op != "REMOVED" and not (title or "").strip(" —-:：\t"):
            raise DeltaError("Missing rule title: " + rid)
        if rid in touched or (op == "ADDED") == (rid in rules):
            raise DeltaError("Conflicting, duplicate or missing rule: " + op + " " + rid)
        touched.add(rid)
        new = ""
        if op != "REMOVED":
            check_scenarios(block, module, rid, title)
            new = re.sub(r"^##\s+" + op + r"\s+", "## ", block, count=1).rstrip() + "\n\n"
        if rid in rules:
            start, end, depth = rules[rid]
            if depth == 3 and new:
                # Keep the rule and its scenario headings nested under their existing section.
                for offset, _ in reversed(headings(new, r"#{2,5}\s+.+")):
                    new = new[:offset] + "#" + new[offset:]
            replacements.append((start, end, new))
        else:
            additions.append(new)
    for start, end, new in sorted(replacements, reverse=True):
        current = current[:start] + new + current[end:]
    body = "\n\n".join(part.rstrip() for part in [current, *additions] if part.strip())
    sections = headings(body, r"#{2,3}\s+.+")
    split = sections[0][0] if sections else len(body)
    prefix, body = body[:split], body[split:]
    prefix = re.sub(r"^> 最后归档[：:].*\n?", "", prefix, flags=re.M)
    stamp = "> 最后归档：{} @ {}".format(version, day)
    prefix = (prefix.strip() or "# {} 模块规格".format(module)) + "\n\n" + stamp + "\n\n"
    return (prefix + body).rstrip() + "\n"


def merge_knowledge(current, update, module):
    prefix, existing = chunks(current, r"##\s+(.+)")
    sections = {}
    for m, block in existing:
        title = m[1].strip()
        if title in sections:
            raise DeltaError("Ambiguous knowledge heading: " + title)
        sections[title] = block
    _, edits = chunks(update, r"##\s+(.+)")
    if not edits:
        raise DeltaError("Use ## UPSERT title or ## REMOVED title for a knowledge update.")
    seen = set()
    for m, block in edits:
        edit = re.fullmatch(r"(UPSERT|REMOVED)\s+(.+)", m[1])
        if not edit or edit[2].strip() in seen:
            raise DeltaError("Invalid or repeated knowledge edit: " + m[1])
        op, title = edit[1], edit[2].strip()
        seen.add(title)
        if op == "REMOVED":
            if title not in sections:
                raise DeltaError("Unknown knowledge heading: " + title)
            del sections[title]
        else:
            body = block.partition("\n")[2].strip()
            if not body:
                raise DeltaError("Empty knowledge section: " + title)
            sections[title] = "## " + title + "\n\n" + body
    return (prefix.strip() or "# {} 模块知识".format(module)) + "\n\n" + "\n\n".join(
        block.strip() for block in sections.values()) + "\n"
