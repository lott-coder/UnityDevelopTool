"""Original change/module/subcategory workflow with independently maintained spec and knowledge."""
import datetime
import difflib
import hashlib
import json
import re
from pathlib import Path

from archive_markdown import DeltaError, chunks, headings
from archive_topics import merge_documents, module_baseline, topic_pages
from archive_store import Transaction, checked, digest, encoded_json, label


STAGES = ["01-requirements.md", "02-design.md", "03-plan.md", "04-review-report.md",
          "05-issues.md", "06-knowledge-update.md"]
DELTA = "07-spec-delta.md"
META = ".iteration.json"


def object_at(tx, path, default):
    raw = tx.read(path)
    try:
        value = default if raw is None else json.loads(raw.decode("utf-8-sig"))
    except ValueError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object: " + path)
    return value


def validate_global_index(index):
    for field in ("modules", "tasks"):
        entries = index.get(field)
        if not isinstance(entries, dict):
            raise ValueError("change/versions.json requires an object for " + field)
        for key, entry in entries.items():
            if not isinstance(entry, dict):
                raise ValueError(f"Invalid change/versions.json entry: {field}/{key}")
            if field == "modules" and not isinstance(entry.get("subCategories", {}), dict):
                raise ValueError(f"Invalid subCategories in change/versions.json: {key}")
            if field == "tasks" and any(not isinstance(entry.get(k), str) or not entry[k]
                                         for k in ("id", "path", "input", "report")):
                raise ValueError(f"Incomplete task receipt in change/versions.json: {key}")


def check_module_indices(tx):
    index = object_at(tx, "change/versions.json", {})
    validate_global_index(index)
    errors = []
    for module, entry in sorted(index["modules"].items()):
        path = f"change/{label(module, 'module')}/version.json"
        try:
            if tx.read(path) is None:
                errors.append("Missing registered module index: " + path)
                continue
            info = object_at(tx, path, {})
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if info.get("module", module) != module or not isinstance(info.get("subCategories", {}), dict):
            errors.append(f"Invalid module index: {path}")
        for key in ("currentSubCategory", "status", "subCategories"):
            if key in entry and (key not in info or info[key] != entry[key]):
                errors.append(f"{path} disagrees with change/versions.json: {key}")
    for receipt in index["tasks"].values():
        path = receipt["path"]
        report = checked(tx.root, path)
        if not report.is_file():
            errors.append("Missing archived task: " + path)
        elif digest(report.read_bytes()) != receipt["report"]:
            errors.append("Archived task SHA-256 mismatch: " + path)
    for folder in sorted(checked(tx.root, "change").iterdir()):
        module = folder.name
        if module.startswith(".") or module in index["modules"] or not folder.is_dir():
            continue
        path = f"change/{module}/version.json"
        if checked(tx.root, path).is_file():
            errors.append(f"{path} is not registered in change/versions.json")
    for layer in ("spec", "knowledge"):
        # An indexed note can belong to a secondary module with no change history of its own.
        index_path = layer + "/README.md"
        contents = tx.text(index_path)
        pattern = r"(?:- |\|[^|]+\|\s*)\[([^\]]+)\]\(([^)]+\.md)\)(?:\s*\|.*)?\s*"
        for _, link in headings(contents, pattern):
            if link[2] not in (link[1], link[1] + ".md") or any(p in ("", ".", "..") for p in link[2].split("/")):
                continue
            if not checked(tx.root, layer + "/" + link[2]).is_file():
                errors.append(f"{index_path} links to a missing module document: {link[2]}")
        linked = set(re.findall(r"\]\((?:\./)?([^()/#]+\.md)(?:#[^)]*)?\)", contents))
        for note in sorted(checked(tx.root, layer).glob("*.md")):
            if note.name.casefold() != "readme.md" and (not note.name.startswith("_") or note.stem == "_misc"):
                try:
                    topic_pages(tx, layer, note.stem)
                except DeltaError as exc:
                    errors.append(str(exc))
                if note.name not in linked:
                    print(f"提示 {layer}/{note.name}：未在 {index_path} 中找到该文档的链接。")
    if errors:
        raise ValueError("\n".join(errors))


def next_version(previous, kind):
    if kind not in ("major", "minor", "patch"):
        raise ValueError("bump must be major, minor or patch.")
    if previous is None:
        return "v0.0.1"
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", previous)
    if not match:
        raise ValueError("Invalid previous version: " + str(previous))
    numbers = list(map(int, match.groups()))
    slot = ("major","minor","patch").index(kind)
    numbers[slot] += 1
    numbers[slot+1:] = [0] * (2-slot)
    return "v" + ".".join(map(str, numbers))


def subcategory_history(tx, module, sub, info):
    path = f"change/{module}/{sub}/version.json"
    history = object_at(tx, path, {})
    entries = history.get("versions", [])
    if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
        raise ValueError("Invalid versions array in " + path)
    versions = [history[key] for key in ("version", "currentVersion") if key in history]
    if entries:
        versions.append(entries[-1].get("version"))
    if not versions and sub in info["subCategories"]:
        versions.append(info["subCategories"][sub].get("currentVersion"))
    if versions:
        current = versions[0]
        if (not isinstance(current, str) or not re.fullmatch(r"v\d+\.\d+\.\d+", current)
                or any(value != current for value in versions)):
            raise ValueError("Invalid or conflicting version in " + path)
        if not entries:
            entries = [{**history, "version": current}]
            entries[0].pop("versions", None)
        history.pop("version", None)
        history["currentVersion"] = current
    elif tx.read(path) is not None:
        raise ValueError("Cannot determine previous version in " + path)
    history.setdefault("subCategory", sub)
    history.setdefault("parentModule", module)
    history["versions"] = entries
    return history


def module_indices(tx, module):
    global_index = object_at(tx, "change/versions.json", {"modules": {}})
    modules = global_index.setdefault("modules", {})
    for existing in modules:
        if existing != module and existing.casefold() == module.casefold():
            raise ValueError("Use the existing module spelling: " + existing)
    default = dict(modules.get(module, {}))
    default.update(module=module)
    info = object_at(tx, "change/" + module + "/version.json", default)
    info.setdefault("currentSubCategory", None)
    info.setdefault("status", "idle")
    info.setdefault("subCategories", {})
    return global_index, info


def store_indices(tx, module, global_index, info):
    global_index["modules"][module] = {**global_index["modules"].get(module, {}),
                                      **{k:info[k] for k in ("currentSubCategory", "status", "subCategories")}}
    tx.put("change/" + module + "/version.json", encoded_json(info))
    tx.put("change/versions.json", encoded_json(global_index))


def index_module(tx, layer, module=None):
    path = layer + "/README.md"
    old = tx.text(path)
    text = old or ("# 模块规格\n" if layer == "spec" else "# 模块知识\n")
    if module and "](" + module + ".md)" not in text:
        text = text.rstrip() + "\n\n- [{}]({}.md)\n".format(module, module)
    if old != text:
        tx.put(path, text)


def check_spelling(names, value):
    for other in names:
        if other != value and other.casefold() == value.casefold():
            raise ValueError("Use the existing spelling: " + other)


def materials(tx, folder):
    source = checked(tx.root, folder)
    if not source.exists():
        return {}
    result = {}
    for child in sorted(source.rglob("*")):
        rel = child.relative_to(source).as_posix()
        checked(tx.root, folder + "/" + rel)
        if child.is_file() and rel != META:
            if rel.split("/")[0].casefold() in ("version.json", "tasks"):
                raise ValueError("Reserved work file: " + rel)
            result[rel] = tx.read(folder + "/" + rel)
    return result


def active(tx, module):
    return object_at(tx, "change/" + module + "/_tmp/" + META, {})


def baselines(tx):
    result = {}
    for layer in ("spec","knowledge"):
        for path in checked(tx.root,layer).glob("*.md"):
            if path.name.casefold() != "readme.md":
                rel = path.relative_to(tx.root).as_posix()
                result[rel] = module_baseline(tx, layer, path.stem)
    return result


def per_module(update, primary, layer):
    """Allow native multi-module headings; R1 has a separate namespace in each module."""
    current = primary
    result = {}
    _, sections = chunks(update,r"##\s+(.+)")
    if not sections:
        raise DeltaError("No update sections in " + layer)
    for header, block in sections:
        name = re.fullmatch(r"(\S+)\s+模块",header[1])
        if not name and header[1].startswith("跨模块变更"):
            name = re.search(layer + r"/([\w-]+)\.md",header[1])
        if name:
            current = label(name[1],"related module")
            continue
        marked = re.match(r"^##\s+(ADDED|MODIFIED|REMOVED)\s+(R\d+)[（(]([\w-]+)[）)]\s*",block)
        if marked:
            if marked[3] != current:
                raise DeltaError("Annotated rule does not match its module: " + header[1])
            block = "## "+marked[1]+" "+marked[2]+" "+block[marked.end():]
        result.setdefault(current,[]).append(block)
    if not result:
        raise DeltaError("Empty module update in " + layer)
    return {key:"\n".join(parts) for key,parts in result.items()}


def owner_of(tx, task_id):
    modules = object_at(tx,"change/versions.json",{}).get("modules",{})
    for name, info in modules.items():
        if info.get("status") == "wip":
            state = active(tx,label(name,"module"))
            if str(state.get("id","")).casefold() == task_id.casefold():
                return state
    return {}


def plan_status(tx, module, sub, status, version, note_missing=False):
    docs = checked(tx.root, "docs") if (tx.root/"docs").exists() else None
    plans = list(docs.glob("WorkPlan_*.md")) if docs else []
    if not plans:
        return "未找到滚动工作计划；本次迭代独立记录。" if note_missing else ""
    def sort_key(path):
        return [int(p) if i % 2 else p for i,p in enumerate(re.split(r"(\d+)", path.name))]
    chosen = max(plans, key=sort_key)
    rel = chosen.relative_to(tx.root).as_posix()
    lines = tx.text(rel).splitlines(keepends=True)
    matches = []
    for i, line in enumerate(lines):
        cells = [c.strip().strip(chr(96)) for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and module in cells and sub in cells:
            matches.append(i)
    if len(matches) != 1:
        return "{} 中匹配 {} / {} 的工作项有 {} 个，未更改。".format(rel, module, sub, len(matches))
    i = matches[0]
    cell = re.search(r"\|(\s*[☐◐✓][^|]*?)\|\s*$", lines[i])
    if not cell:
        return rel + " 中的工作项状态列格式未识别。"
    if status == "wip" and cell[1].strip().startswith("✓"):
        return ""
    if status == "closed":
        if cell[1].strip() != "◐ 进行中 wip":
            return ""
        value = "☐ 待开始"
    elif status == "wip":
        value = "◐ 进行中 wip"
    else:
        value = "✓ 已归档 → change/{}/{}/ {}".format(module, sub, version)
    lines[i] = lines[i][:cell.start(1)] + " " + value + " " + lines[i][cell.end(1):]
    text = "".join(lines)
    counts = re.findall(r"(?m)^\s*\|.*?\|\s*([☐◐✓])[^|]*\|\s*$",text)
    def tally(m):
        body = re.sub(r"(共\s*)\d+(\s*项)", lambda v: v[1]+str(len(counts))+v[2], m[0])
        return re.sub(r"([☐◐✓])(\s*[:：]\s*)\d+", lambda v: v[1]+v[2]+str(counts.count(v[1])),body)
    tx.put(rel, re.sub(r"(?m)^.*进度统计.*$",tally,text))
    return ""


def initialize(tx, module, sub, task_id, bump, adopt=False):
    module, sub, task_id = label(module,"module"), label(sub,"subcategory"), label(task_id,"id")
    glob, info = module_indices(tx, module)
    check_spelling(info["subCategories"], sub)
    if task_id.casefold() in glob.get("tasks", {}):
        raise ValueError("Task already archived: " + task_id)
    base = "change/" + module
    if checked(tx.root, base + "/_drafts/" + task_id).exists():
        raise ValueError("A closed draft already uses this task ID: " + task_id)
    work = base + "/_tmp"
    state = active(tx, module)
    if state and (state["id"],state["subCategory"],state["bump"]) == (task_id,sub,bump):
        return tx.root/work
    existing = materials(tx, work)
    if state or owner_of(tx,task_id) or (not adopt and (existing or info["status"] == "wip")):
        raise ValueError("Module already has a working iteration: " + work)
    if adopt and (not existing or info.get("currentSubCategory") not in (None,sub)):
        raise ValueError("No matching unowned working documents to adopt.")
    prior = subcategory_history(tx, module, sub, info)
    version = next_version(prior.get("currentVersion"), bump)
    state = {"id":task_id,"module":module,"subCategory":sub,"version":version,"bump":bump,
             "baselines":baselines(tx),
             "specBase":module_baseline(tx, "spec", module),
             "knowledgeBase":module_baseline(tx, "knowledge", module)}
    tx.put(work+"/"+META, encoded_json(state))
    for i, name in enumerate(STAGES):
        if name in existing:
            continue
        previous = tx.read(base+"/"+sub+"/"+name) if i < 3 else None
        tx.put(work+"/"+name, previous or ("# " + name[:-3] + "\n"))
    note = plan_status(tx,module,sub,"wip",version,note_missing=True)
    if note:
        tx.put(work+"/"+STAGES[4], tx.text(work+"/"+STAGES[4]).rstrip()+"\n\n"+note+"\n")
    info.update(currentSubCategory=sub,status="wip")
    store_indices(tx,module,glob,info)
    return tx.root/work


def close_draft(tx, module, task_id):
    module, task_id = label(module, "module"), label(task_id, "id")
    work = f"change/{module}/_tmp"
    destination = f"change/{module}/_drafts/{task_id}"
    state = active(tx, module)
    saved = object_at(tx, destination + "/" + META, {})
    if saved.get("id") == task_id and saved.get("module") == module:
        return tx.root/destination
    if state.get("id") != task_id or state.get("module") != module:
        raise ValueError("Select the active module and task ID.")
    if checked(tx.root, destination).exists():
        raise ValueError("Draft destination already exists: " + destination)
    glob, info = module_indices(tx, module)
    files = materials(tx, work)
    files[META] = tx.read(work + "/" + META)
    for name, data in files.items():
        tx.put(destination + "/" + name, data)
        tx.put(work + "/" + name, None)
    plan_status(tx, module, state["subCategory"], "closed", state["version"])
    info.update(currentSubCategory=None, status="idle")
    store_indices(tx, module, glob, info)
    return tx.root/destination


def choose_update(task, field, docs, filename):
    supplied = task.get(field, "")
    if not isinstance(supplied,str):
        raise ValueError(field + " must be Markdown text.")
    staged = docs.get(filename,b"").decode("utf-8-sig").strip()
    if filename == STAGES[5] and not re.search(r"(?m)^##\s+(UPSERT|REMOVED|TOPIC)\s",staged):
        staged = ""  # Plain 06-knowledge-update.md may be a human-maintained summary.
    if supplied.strip() and staged and supplied.strip().replace("\r\n","\n") != staged.replace("\r\n","\n"):
        raise DeltaError("Different inline and staged contents for " + filename)
    return (supplied.strip() or staged).replace("\r\n","\n")


def live_changes(tx, task, state, docs, module, version, day, promote=True):
    new_files = {}
    edits = {}
    default_topic = task.get("subcategory") or state.get("subCategory") or "general"
    for field,layer,filename,basekey in (
            ("spec_delta","spec",DELTA,"specBase"),
            ("knowledge_update","knowledge",STAGES[5],"knowledgeBase")):
        update = choose_update(task, field, docs, filename)
        if not update:
            if field=="spec_delta" and task.get("behavior_changed") and promote:
                raise DeltaError("A behavior change requires 07-spec-delta.md or spec_delta.")
            continue
        if field=="spec_delta" and task.get("behavior_changed") is False:
            raise DeltaError("behavior_changed=false conflicts with a specification delta.")
        edits[filename] = (update+"\n").encode("utf-8")
        if not promote:
            continue
        for target, section in per_module(update,module,layer).items():
            path = layer+"/"+target+".md"
            actual = module_baseline(tx, layer, target)
            supplied_base = field.split("_")[0]+"_base"
            if (target == module and basekey in state and state[basekey] != actual or
                    target == module and supplied_base in task and task[supplied_base] != actual or
                    "baselines" in state and state["baselines"].get(path) != actual):
                raise DeltaError("Baseline changed: " + path + ". Review current text and rebase before archiving.")
            new_files.update(merge_documents(tx, layer, target, section, version, day, default_topic))
    return new_files, edits


def project_archive(tx, task, report, original_hash, legacy=False, old_docs=None):
    owner = owner_of(tx, task["id"])
    module = label(task.get("module",owner.get("module","_misc")),"module")
    fallback = task["id"] if task["id"].casefold() not in ("readme","version","versions","tasks") else "task-"+task["id"]
    sub = label(task.get("subcategory",owner.get("subCategory",fallback)),"subcategory")
    if owner and (owner["module"],owner["subCategory"],owner["id"]) != (module,sub,task["id"]):
        raise ValueError("Task ID belongs to a different active iteration.")
    task_id = task["id"]
    glob, info = module_indices(tx,module)
    check_spelling(info["subCategories"], sub)
    receipts = glob.setdefault("tasks",{})
    receipt = receipts.get(task_id.casefold())
    if receipt:
        path = receipt["path"]
        data = tx.read(path)
        if (receipt["id"] != task_id or receipt["input"] != original_hash or digest(data) != receipt["report"]
                or legacy and digest(report) != receipt["report"]):
            raise ValueError("Task already exists with different content: " + task_id)
        return tx.root/path
    state = active(tx,module)
    own = bool(state) and state.get("id")==task_id
    if (own and sub != state["subCategory"]) or (
            not own and info.get("currentSubCategory")==sub and info.get("status")=="wip"):
        raise ValueError("Working iteration belongs to a different task or subcategory.")
    base = "change/"+module+"/"+sub
    work = "change/"+module+"/_tmp"
    if not state and materials(tx,work):
        raise ValueError("Unowned documents under "+work+"; use init --adopt to include them.")
    version_file = base+"/version.json"
    history = subcategory_history(tx, module, sub, info)
    bump = task.get("bump",state["bump"] if own else "patch")
    version = next_version(history.get("currentVersion"),bump)
    if own and version != state["version"]:
        original = object_at(tx, version_file, {})
        # Older init computed v0.0.1 for a snapshot that used only the "version" field.
        old_snapshot_plan = (state["version"] == "v0.0.1" and state["bump"] == bump
                             and "version" in original and "currentVersion" not in original
                             and "versions" not in original)
        if not old_snapshot_plan:
            raise ValueError("Working iteration version does not match the archive.")
    today = datetime.date.today().isoformat()
    docs = materials(tx,work) if own else dict(old_docs or {})
    confirmed = task["status"]=="done" and not legacy
    live, edits = ({}, {}) if legacy else live_changes(tx,task,state if own else {},docs,module,version,today,confirmed)
    docs.update(edits)
    note = plan_status(tx,module,sub,"archived",version) if confirmed else ""
    if note:
        docs[STAGES[4]] = docs.get(STAGES[4],b"") + ("\n"+note+"\n").encode("utf-8")
    for layer in ("spec","knowledge"):
        index_module(tx,layer)
    for path, new in live.items():
        tx.put(path,new)
        layer, module_file, *topic_file = path.split("/")
        index_module(tx, layer, module_file if topic_file else Path(module_file).stem)
    report_rel = base+"/tasks/"+task_id+".md"
    if tx.read(report_rel) is not None:
        raise ValueError("Unindexed existing task report: " + report_rel)
    tx.put(report_rel,report)
    # Merge the supplied working files. A direct consultation must not erase
    # the latest feature design merely because it supplied no stage documents.
    for name,content in docs.items():
        tx.put(base+"/"+name,content)
        tx.put(base+"/tasks/"+task_id+"/"+name,content)
    entry = {"version":version,"date":today,"type":bump,"description":task["title"],"status":"archived",
             "taskId":task_id,"outcome":task["status"],"path":report_rel,"materials":sorted(docs)}
    history["versions"].append(entry)
    history.update(currentVersion=version,status="archived",description=task["title"],managedFiles=sorted(docs))
    tx.put(version_file,encoded_json(history))
    info["subCategories"][sub] = {"currentVersion":version,"status":"archived","path":base,"description":task["title"]}
    if own:
        for name in materials(tx,work):
            tx.put(work+"/"+name,None)
        tx.put(work+"/"+META,None)
        info.update(currentSubCategory=None,status="idle")
    receipts[task_id.casefold()] = {"id":task_id,"input":original_hash,"report":digest(report),"path":report_rel}
    store_indices(tx,module,glob,info)
    return tx.root/report_rel


def review(tx, module, operation):
    module = label(module,"module")
    state = active(tx,module)
    if operation=="status":
        glob, info = module_indices(tx,module)
        return json.dumps({"module":info,"iteration":state or None,
                           "workingFiles":sorted(materials(tx,"change/"+module+"/_tmp")) if state else [],
                           "spec_base":module_baseline(tx, "spec", module),
                           "knowledge_base":module_baseline(tx, "knowledge", module)},ensure_ascii=False,indent=2)
    if not state:
        raise ValueError("No active iteration in change/"+module+"/_tmp")
    docs = materials(tx,"change/"+module+"/_tmp")
    live, _ = live_changes(tx,{},state,docs,module,state["version"],datetime.date.today().isoformat())
    if operation=="validate":
        return "Validated {} live document update(s).".format(len(live))
    return "".join(line for path,new in live.items() for line in difflib.unified_diff(
        tx.text(path).splitlines(keepends=True),new.splitlines(keepends=True),fromfile=path,tofile=path+" (proposed)"))


def record_issue(root, module, task_id, error):
    tx = Transaction(root)
    if active(tx,module).get("id") == task_id:
        path = "change/"+module+"/_tmp/"+STAGES[4]
        old = tx.text(path)
        message = "- 归档校验失败：" + str(error)
        if message not in old.splitlines():
            tx.put(path,old.rstrip()+"\n\n"+message+"\n")
            tx.commit()
