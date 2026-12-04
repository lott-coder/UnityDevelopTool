"""Archive a direct or workflow task. Requires Python 3.8+ and the standard library."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import re
import datetime
sys.dont_write_bytecode = True  # --store user also keeps the installed script directory read-only.
from archive_layers import (DeltaError, active, baselines, initialize, label, live_changes, materials, object_at, owner_of, project_archive,
                           close_draft, record_issue, review, index_module, validate_global_index)
from archive_store import Transaction, checked, encoded_json, exclusive, project_archive_root, recover
from archive_topics import module_baseline
import unicodedata


FIELDS = {"id", "title", "mode", "status", "summary", "verification", "files", "follow_up"}
CHECK_FIELDS = {"check", "result", "detail"}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def require_fields(record, fields, label):
    if not isinstance(record, dict):
        raise ValueError(label + " must be a JSON object")
    missing = fields.difference(record)
    extra = set(record).difference(fields)
    if missing or extra:
        raise ValueError("{}: missing fields {}; unknown fields {}".format(
            label, sorted(missing), sorted(extra)))


def require_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(label + " must be a non-empty string")
    if any(unicodedata.category(char) in {"Cc", "Cs"} and char not in "\r\n\t" for char in value):
        raise ValueError(label + " contains invalid text characters")
    return value


def require_choice(value, choices, label):
    if value not in choices:
        raise ValueError(label + " must be one of " + ", ".join(choices))


def validate(record):
    if not isinstance(record, dict):
        raise ValueError("Expected task object")
    options = {"module", "subcategory", "bump", "behavior_changed", "spec_delta", "knowledge_update",
               "spec_base", "knowledge_base"}
    for field in ("spec_base","knowledge_base"):
        if record.get(field) is not None and not re.fullmatch(r"[0-9a-f]{64}",require_text(record[field],field)):
            raise ValueError(field + " must be a SHA-256 hex digest or null.")
    require_fields({k:v for k,v in record.items() if k not in options}, FIELDS, "task")
    if "behavior_changed" in record and type(record["behavior_changed"]) is not bool:
        raise ValueError("behavior_changed must be true or false.")
    for field in ("module", "subcategory"):
        if field in record:
            label(record[field], field)
    if "bump" in record:
        require_choice(record["bump"], ("major", "minor", "patch"), "bump")
    label(record["id"], "id")
    require_text(record["title"], "title")
    if len(record["title"].splitlines()) != 1 or record["title"].endswith(("\n", "\r")):
        raise ValueError("title must fit on one line")
    require_text(record["summary"], "summary")
    require_choice(record["mode"], ("direct", "workflow"), "mode")
    require_choice(record["status"], ("done", "partial", "blocked", "cancelled"), "status")
    for key in ("files", "follow_up"):
        if not isinstance(record[key], list):
            raise ValueError(key + " must be an array")
        for index, value in enumerate(record[key]):
            require_text(value, "{}[{}]".format(key, index))
    checks = record["verification"]
    if not isinstance(checks, list) or not checks:
        raise ValueError("verification requires at least one check; use not-run or "
                         "not-applicable with a reason when appropriate")
    for index, entry in enumerate(checks):
        check_label = "verification[{}]".format(index)
        require_fields(entry, CHECK_FIELDS, check_label)
        require_text(entry["check"], check_label + ".check")
        require_text(entry["detail"], check_label + ".detail")
        require_choice(entry["result"], ("passed", "failed", "not-run", "not-applicable"),
                       check_label + ".result")
        if record["status"] == "done" and entry["result"] in ("failed", "not-run"):
            raise ValueError("done conflicts with " + entry["result"]
                             + "; record the outstanding work as partial or blocked")


def bullet(text):
    return "- " + text.replace("\n", "\n  ")


def render(task):
    # Keep user-supplied Markdown and line breaks readable in the saved document.
    lines = ["# " + task["title"], "", "- 任务 ID：" + task["id"],
             "- 模式：" + task["mode"], "- 状态：" + task["status"], "",
             "## 完成情况", "", task["summary"], "", "## 验证记录", ""]
    for check in task["verification"]:
        lines.append(bullet("[{}] {}\n{}".format(check["result"], check["check"], check["detail"])))
    for key, heading in (("files", "涉及文件"), ("follow_up", "后续事项")):
        lines.extend(["", "## " + heading, ""])
        lines.extend(bullet(item) for item in task[key])
        if not task[key]:
            lines.append("（无）")
    # Distinguish all input fields even when two Markdown lists render identically.
    canonical = json.dumps(task, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    lines.extend(["", "<!-- input-sha256: " + hashlib.sha256(canonical.encode("ascii")).hexdigest() + " -->"])
    return ("\n".join(lines) + "\n").encode("utf-8")


def check_local_entry(path, expected_type):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("Refusing link or junction: " + str(path))
    if not expected_type(info.st_mode):
        raise ValueError("Unexpected file type: " + str(path))


def user_archive_directory(project):
    if os.name == "nt":
        state = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
    elif sys.platform == "darwin":
        state = Path.home() / "Library/Application Support"
    else:
        state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    label = "".join(c if c.isalnum() or c in "-_" else "-" for c in project.name)[:45] or "project"
    digest = hashlib.sha256(os.fsencode(os.path.normcase(str(project)))).hexdigest()[:16]
    state = state.expanduser().resolve()
    subdirectories = ("UnityDevelopTool", "task-archive", label + "-" + digest)
    destination = state.joinpath(*subdirectories).resolve()
    if destination == project or project in destination.parents:
        raise ValueError("User archive location falls inside the read-only project")
    state.mkdir(parents=True, exist_ok=True)
    return state, subdirectories


def storage_root(project, store):
    project = project.resolve(strict=True)
    if not project.is_dir():
        raise ValueError("--project must be an existing directory.")
    if store == "project":
        return project_archive_root(project)
    directory, parts = user_archive_directory(project)
    for part in parts:
        directory = directory / part
        directory.mkdir(exist_ok=True)
        check_local_entry(directory, stat.S_ISDIR)
    return directory


def legacy_import(tx, directory, source=None):
    source = source or tx
    index_path = "change/versions.json"
    index = object_at(tx, index_path, {"modules": {}})
    missing_tasks = "tasks" not in index
    index.setdefault("tasks", {})
    validate_global_index(index)
    if missing_tasks:
        tx.put(index_path, encoded_json(index))
    for layer in ("spec","knowledge"):
        index_module(tx,layer)
        folder = checked(tx.root,layer)
        if folder.is_dir():
            for note in sorted(folder.glob("*.md")):
                if note.name.casefold() != "readme.md":
                    index_module(tx,layer,note.stem)
    if directory is None:
        directories = ["docs/task-archive", "AI工具链/归档/记录"]
    else:
        directories = [directory]
    count = 0
    for relative in directories:
        folder = checked(source.root, relative) if relative else source.root
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            check_local_entry(path, stat.S_ISREG)
            content = path.read_bytes()
            text = content.decode("utf-8-sig")
            if not text.startswith("# ") or "<!-- input-sha256:" not in text:
                continue
            fields = dict(re.findall(r"(?m)^- (任务 ID|模式|状态)：([^\r\n]+)", "\n".join(text.splitlines()[:5])))
            fingerprint = re.search(r"<!-- input-sha256: ([a-f0-9]{64}) -->\s*$", text)
            if not fingerprint or set(fields) != {"任务 ID","模式","状态"}:
                raise ValueError("Incomplete legacy report: " + str(path))
            task_id = fields["任务 ID"]
            label(task_id, "id")
            record = {"id":task_id, "title":text.splitlines()[0][2:], "status":fields["状态"],
                      "module":"legacy", "subcategory":"imported", "mode":fields["模式"]}
            old_docs = materials(source, "docs/workflow/"+task_id) if relative == "docs/task-archive" else {}
            project_archive(tx, record, content, fingerprint[1], legacy=True, old_docs=old_docs)
            count += 1
    # Preserve existing module notes; a hand-edited current module always takes precedence.
    old = checked(source.root,"docs/knowledge") if directory is None else None
    if old and old.is_dir():
        for path in sorted(old.rglob("*.md")):
            checked(source.root,path.relative_to(source.root).as_posix())
            check_local_entry(path, stat.S_ISREG)
            rel = path.relative_to(old)
            if rel.as_posix().casefold() == "readme.md":
                continue
            module = rel.with_suffix("").as_posix()
            dest = "knowledge/"+rel.as_posix()
            if tx.read(dest) is None:
                tx.put(dest,path.read_bytes())
            index_module(tx,"knowledge",module)
    return count


def read_task(args):
    raw = sys.stdin.buffer.read() if args.input=="-" else Path(args.input).read_bytes()
    task = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(task,dict):
        raise ValueError("Expected task object")
    for key, path in (("spec_delta",args.delta_file),("knowledge_update",args.knowledge_file)):
        if path:
            if key in task:
                raise ValueError("Use file or inline text for "+key)
            task[key] = path.read_text(encoding="utf-8-sig")
    validate(task)
    return task


def execute(args):
    operation = args.command
    task = read_task(args) if operation == "archive" else None
    root = storage_root(args.project,args.store)
    readonly = operation in ("validate","status","spec-diff")
    with exclusive(root):
        recover(root,readonly)
        tx = Transaction(root)
        if operation == "archive":
            content = render(task)
            fingerprint = re.search(rb"input-sha256: ([0-9a-f]{64})",content.splitlines()[-1])[1].decode()
            try:
                result = project_archive(tx,task,content,fingerprint)
            except DeltaError as exc:
                module = task.get("module") or owner_of(tx,task["id"]).get("module","_misc")
                record_issue(root,module,task["id"],exc)
                raise
        elif operation == "init":
            result = initialize(tx,args.module,args.subcategory,args.id,args.bump,args.adopt)
        elif operation == "close-draft":
            result = close_draft(tx, args.module, args.id)
        elif operation == "migrate":
            if args.store == "user":
                count = legacy_import(tx, "")
            else:
                count = legacy_import(tx, None, Transaction(args.project.resolve()))
            result = "Checked {} legacy report(s); originals retained.".format(count)
        elif operation == "recover":
            result = "Archive recovery complete."
        elif operation == "rebase":
            module = label(args.module,"module")
            state = active(tx,module)
            if state.get("id") != args.id:
                raise ValueError("Select the active task ID.")
            folder = "change/"+module+"/_tmp"
            state["baselines"] = baselines(tx)
            for key, directory in (("specBase","spec"),("knowledgeBase","knowledge")):
                state[key] = module_baseline(tx, directory, module)
            live_changes(tx,{},state,materials(tx,folder),module,state["version"],datetime.date.today().isoformat())
            tx.put(folder+"/.iteration.json",encoded_json(state))
            result = "Validated working delta against current baselines."
        else:
            module = args.module
            if module is None:
                modules = object_at(tx,"change/versions.json",{}).get("modules",{})
                if operation == "status":
                    return json.dumps(modules,ensure_ascii=False,indent=2)
                wip = [key for key,info in modules.items() if info.get("status")=="wip"]
                if len(wip) != 1:
                    raise ValueError("Specify --module; active modules: "+", ".join(wip))
                module = wip[0]
            try:
                result = review(tx,module,operation)
            except DeltaError as exc:
                if operation == "validate":
                    record_issue(root,module,active(tx,module).get("id"),exc)
                raise
        if not readonly:
            tx.commit()
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("archive","init","close-draft","status","validate","spec-diff","rebase","migrate","recover"):
        opts = sub.add_parser(name)
        opts.add_argument("--project", type=Path, default=Path.cwd())
        opts.add_argument("--store", choices=("project","user"), default="project")
        if name == "archive":
            opts.add_argument("--input", required=True, help="UTF-8 task JSON or - for stdin")
            opts.add_argument("--delta-file", type=Path, help="Original-format 07-spec-delta.md")
            opts.add_argument("--knowledge-file", type=Path, help="Markdown knowledge section edits")
        if name in ("init","close-draft","status","validate","spec-diff","rebase"):
            opts.add_argument("--module",required=name in ("init","close-draft","rebase"))
        if name in ("init","close-draft","rebase"):
            opts.add_argument("--id",required=True)
        if name == "init":
            opts.add_argument("--subcategory",required=True)
            opts.add_argument("--bump",choices=("major","minor","patch"),default="patch")
            opts.add_argument("--adopt",action="store_true",help="Claim existing original-format _tmp documents")
    try:
        print(execute(parser.parse_args()))
    except (OSError, ValueError, RecursionError, KeyError, TypeError) as exc:
        parser.exit(1,"archive: {}\n".format(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()


