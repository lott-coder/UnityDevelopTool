"""Install Unity skills, custom Codex agents, handbooks and the independent archiver."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
AI = ROOT / "AI工具链"
sys.dont_write_bytecode = True
sys.path.insert(0,str(AI / "归档"))
sys.path.insert(0,str(AI / "Codex"))
from local_install import local_exclusions, verify_git_exclusions
sys.path.insert(0, str(ROOT / "脚手架/验收"))
sys.path.insert(0, str(ROOT / "脚手架/UnityCLI"))
import install_compile
import mcp_install
import parrelsync_install
import pipeline_install
from archive_store import Transaction, checked, exclusive, project_archive_root, recover, retry_io
from archive_layers import check_module_indices, object_at, validate_global_index
# Only files matching a known release may replace an existing installation.
BEGIN = "<!-- unity-develop-tool:begin v1 -->"
END = "<!-- unity-develop-tool:end -->"
HISTORY_FILE = "AI工具链/Codex/upgrade-history.json"
LOCAL_COPY = "UnityDevelopTool~"
MARKER = ".unity-tools/LOCAL-ARCHIVE.md"


def safe_path(root, relative):
    target = root / relative
    for part in [target, *target.parents]:
        if part == root:
            break
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("Linked installation path: " + str(part))
        if part == target and not stat.S_ISREG(info.st_mode):
            raise ValueError("Expected a file: " + str(target))
    return target


def append_section(old, section):
    nl = b"\r\n" if b"\r\n" in old else b"\n"
    separator = b"" if not old else (nl if old.endswith(b"\n") else nl + nl)
    return old + separator + section.encode("utf-8").replace(b"\n", nl) + nl


def guidance_bytes(old, block, known_guidance):
    text = old.decode("utf-8-sig")
    normalized = text.replace("\r\n", "\n")
    if BEGIN in normalized or END in normalized:
        if normalized.count(BEGIN) == normalized.count(END) == 1 and block in normalized:
            return old
        if normalized.count(BEGIN) == normalized.count(END) == 1:
            start = old.index(BEGIN.encode())
            end = old.index(END.encode()) + len(END)
            previous = old[start:end]
            if hashlib.sha256(previous.replace(b"\r\n", b"\n")).hexdigest() in known_guidance:
                nl = b"\r\n" if b"\r\n" in previous else b"\n"
                return old[:start] + block.encode().replace(b"\n", nl) + old[end:]
        raise ValueError("Existing managed guidance was edited. Compare it to AI工具链/Codex/project-guidance.md.")
    return append_section(old, block)


def distribution():
    catalog = json.loads((AI / "Codex/catalog.json").read_text(encoding="utf-8"))
    sources = {".unity-tools/task.py": AI / "归档/task.py",
               ".unity-tools/archive-format.md": AI / "归档/格式.md",
               ".unity-tools/UnityTools.ps1": AI / "commands/UnityTools.ps1",
               ".unity-tools/editor_lease.py": AI / "mcp-lock/editor_lease.py",
               ".unity-tools/editor-lease.md": AI / "mcp-lock/README.md",
               ".unity-tools/README.md": AI / "Codex/项目工具.md.in"}
    for helper in ("archive_layers.py", "archive_markdown.py", "archive_store.py", "archive_topics.py"):
        sources[".unity-tools/"+helper] = AI / "归档" / helper
    for agent in catalog["agents"].values():
        sources[".codex/agents/" + agent + ".toml"] = AI / "agents" / (agent + ".toml")
    trees = []
    for skill in catalog["skills"].values():
        folder = AI / "skills" / skill
        if not (folder / "SKILL.md").is_file():
            raise ValueError("Missing skill: " + skill)
        trees.append((folder, ".agents/skills/" + skill))
    for name in ("开发规范", "设计文档", "系统设计", "脚手架"):
        trees.append((ROOT / name, ".unity-tools/" + name))
    trees.append((ROOT / "脚手架/UnityMCP/Startup", mcp_install.BOOTSTRAP))
    for folder, destination in trees:
        for src in sorted(folder.rglob("*")):
            rel = src.relative_to(folder)
            if src.suffix in (".pyc", ".ldtmp", ".ldenc") or {"__pycache__", "测试"}.intersection(rel.parts):
                continue
            if src.is_file():
                sources[destination + "/" + rel.as_posix()] = src
    return sources


def standalone_keys(sources):
    """Map shipped sources to their canonical upgrade keys, including the standalone installer."""
    keys = {src: rel for rel, src in sources.items()}
    for name in ("Install-Codex.py", "Install-Codex.cmd", HISTORY_FILE, "AI工具链/Codex/catalog.json",
                 "AI工具链/Codex/project-guidance.md", "AI工具链/Codex/local_install.py",
                 "AI工具链/Codex/mcp_install.py", "AI工具链/Codex/parrelsync_install.py", "AI工具链/Codex/install_compile.py",
                 "AI工具链/Codex/" + parrelsync_install.BUNDLE, "AI工具链/Codex/" + mcp_install.INVENTORY):
        keys[ROOT/name] = name
    return keys


def plan_files(project, sources, history):
    keys = standalone_keys(sources)
    for src in keys:
        sources[LOCAL_COPY + "/" + src.relative_to(ROOT).as_posix()] = src
    changes = []
    for rel, src in sources.items():
        target = safe_path(project, rel)
        data = src.read_bytes()
        if target.exists():
            previous = target.read_bytes()
            if previous != data:
                if (src.suffix.lower() in {".py", ".md", ".ps1", ".cmd", ".cs", ".in", ".toml",
                                           ".json", ".yaml", ".meta", ".asmdef", ".unity"}
                        and previous.replace(b"\r\n", b"\n") == data.replace(b"\r\n", b"\n")):
                    continue
                previous_hash = hashlib.sha256(previous.replace(b"\r\n", b"\n")).hexdigest()
                key = keys[src]
                if key == "AI工具链/Codex/project-guidance.md":
                    previous_template = previous.decode("utf-8-sig").replace("\r\n", "\n").strip()
                    template_hash = hashlib.sha256(previous_template.encode("utf-8")).hexdigest()
                    if previous_template != src.read_text(encoding="utf-8").strip() and template_hash not in history["guidance"]:
                        raise ValueError("Custom installer template: " + str(target))
                elif previous_hash not in history["files"].get(key, ()):
                    raise ValueError("File differs; compare before updating: " + str(target))
                changes.append((target, data, previous))
        else:
            changes.append((target, data, None))
    return changes


def local_archive(project):
    marker = safe_path(project, MARKER)
    if marker.exists():
        return []
    changes = []
    # When upgrading a root-based archive, copy its state before activating the local marker.
    if safe_path(project, "change/versions.json").is_file():
        recover(project, readonly=True)
        index = object_at(Transaction(project), "change/versions.json", {})
        index.setdefault("tasks", {})  # Older indices acquire this field during local migration.
        validate_global_index(index)
        for layer in ("change", "spec", "knowledge"):
            for directory, dirs, files in os.walk(checked(project, layer)):
                base = Path(directory).relative_to(project)
                for name in dirs:
                    checked(project, (base/name).as_posix())
                for name in files:
                    rel = (base/name).as_posix()
                    data = safe_path(project, rel).read_bytes()
                    dest = safe_path(project, ".unity-tools/" + rel)
                    if not dest.exists():
                        changes.append((dest, data, None))
                    elif dest.read_bytes() != data:
                        raise ValueError("Conflicting local archive file: " + str(dest))
    changes.append((marker, "本工程的本机归档位于本目录下的 change、spec 和 knowledge。\n".encode(), None))
    return changes


def install(project, dry_run, doctor, editor=None, compile_timeout=600):
    if not (project / "ProjectSettings/ProjectVersion.txt").is_file() or not (project / "Assets").is_dir():
        raise ValueError("Select a Unity project with Assets/ and ProjectSettings/ProjectVersion.txt.")
    sources = distribution()
    managed_mcp, need_package = mcp_install.package_state(project, safe_path)
    existing_parrelsync, new_parrelsync, repairs = parrelsync_install.plan(project, safe_path)
    unity_version = install_compile.project_version(project)
    managed_pipeline, need_pipeline = pipeline_install.package_state(project, safe_path, unity_version)
    embedded = []
    modified_files = []
    for name, module, managed, needed in (("MCP", mcp_install, managed_mcp, need_package),
                                          ("Pipeline", pipeline_install, managed_pipeline, need_pipeline)):
        if not managed:
            continue
        if (project / module.PACKAGE_PATH / mcp_install.STAMP).is_file():
            missing, modified = mcp_install.inspect_managed(project, module, safe_path)
            modified_files.extend(modified)
            if missing:
                embedded.append((name, module, missing))
        elif needed:
            embedded.append((name, module, set()))
    client = pipeline_install.windows_client()
    need_client = client is not None and not client.is_file()
    if client and not need_client:
        pipeline_install.check_client(client)
    package_paths = [mcp_install.BOOTSTRAP]
    if managed_pipeline:
        package_paths.append(pipeline_install.PACKAGE_PATH)
    if managed_mcp:
        package_paths.append(mcp_install.PACKAGE_PATH)
    if not existing_parrelsync:
        package_paths.append(parrelsync_install.PACKAGE_PATH)
    exclusions = local_exclusions(project, sources, package_paths)
    history = json.loads((ROOT / HISTORY_FILE).read_text(encoding="utf-8"))
    changes = plan_files(project, sources, history)
    changes.extend(repairs)
    changes.extend(local_archive(project))
    target = safe_path(project, "AGENTS.override.md")
    old = target.read_bytes() if target.exists() else None
    template = (AI / "Codex/project-guidance.md").read_text(encoding="utf-8")
    block, preference = template.split(END)
    data = guidance_bytes(old or b"", block + END, history["guidance"])
    preference = preference.strip()
    if preference not in data.decode("utf-8-sig").replace("\r\n", "\n"):
        data = append_section(data, preference)
    if old != data:
        changes.append((target, data, old))
    uv_dir = mcp_install.uv_location(project)
    uv_file = safe_path(project, ".unity-tools/mcp-uv-path.txt")
    previous_uv = uv_file.read_bytes() if uv_file.exists() else None
    if uv_dir and previous_uv != str(uv_dir).encode("utf-8"):
        changes.append((uv_file, str(uv_dir).encode("utf-8"), previous_uv))
    for name, module, repair in embedded:
        action = "repair required" if repair else "required"
        print(f"{name} package {action}: {module.PACKAGE_PATH}@{module.VERSION}")
        for rel in sorted(repair):
            print(f"MISSING {module.PACKAGE_PATH}/{rel}")
    for path in modified_files:
        print("MODIFIED (preserved) " + str(path))
    if new_parrelsync:
        print("ParrelSync package required: " + parrelsync_install.PACKAGE_PATH + " (upstream tag " + parrelsync_install.VERSION + ")")
    if need_client:
        print(f"Unity CLI required: {client}")
    if not uv_dir:
        print("MCP runtime required: install uv in .unity-tools/mcp-venv")
    for path, _, _ in exclusions + changes:
        print(("MISSING/INCOMPLETE " if doctor else "INSTALL ") + str(path))
    protected = list(sources) + [p + "/package.json" for p in package_paths] + [MARKER, target.name, ".unity-tools/change/versions.json",
                                 ".unity-tools/spec/README.md", ".unity-tools/knowledge/README.md"]
    if not dry_run and not doctor:
        for _, module, repair in embedded:
            if repair:
                changes.extend(mcp_install.repair_embedded(project, module.PACKAGE, module.package_bytes(),
                                                            safe_path, repair))
        for path, data, old in exclusions:
            publish_file(path, data, old)
        verify_git_exclusions(project, protected)
        if need_client:
            pipeline_install.install_client(client)
        if not uv_dir:
            safe_path(project, ".unity-tools/mcp-venv/pyvenv.cfg")
            uv_dir = mcp_install.install_uv(project)
            publish_file(uv_file, str(uv_dir).encode("utf-8"), previous_uv)
        if new_parrelsync:
            parrelsync_install.install_package(project, new_parrelsync)
        for _, module, repair in embedded:
            if not repair:
                (project / ".unity-tools").mkdir(exist_ok=True)
                module.install_package(project)
        # Publish the activation package after its dependency and runtime path are ready.
        changes.sort(key=lambda change: project / mcp_install.BOOTSTRAP in change[0].parents)
        for path, data, old in changes:
            publish_file(path, data, old)
    if doctor:
        incomplete = bool(changes or exclusions or embedded or modified_files or new_parrelsync
                          or need_client or not uv_dir)
        if incomplete and not (project / MARKER).is_file():
            return 1
        if not exclusions:
            verify_git_exclusions(project, protected)
        archive_root = project_archive_root(project)
        with exclusive(archive_root):
            recover(archive_root, readonly=True)
            for index in ("change/versions.json","spec/README.md","knowledge/README.md"):
                if not safe_path(archive_root,index).is_file():
                    print("Missing archive index: " + index)
                    return 1
            check_module_indices(Transaction(archive_root))
        if incomplete:
            return 1
    elif dry_run:
        print("PLAN initialize the workstation archive in .unity-tools and retain original records")
    else:
        migration = subprocess.run([sys.executable,"-B","-X","utf8",str(project/".unity-tools/task.py"),
                                    "migrate","--project",str(project)])
        if migration.returncode:
            raise ValueError("Archive migration incomplete; resolve the reported issue and rerun install.")
        install_compile.verify(project, editor, compile_timeout, safe_path)
    print(("Dry run" if dry_run else "Project") + ": " + str(project))
    print("Local guidance: AGENTS.override.md | Archive: .unity-tools | Installer: " + LOCAL_COPY)
    print("Unity MCP: local package and startup on Editor load; use unity-mcp instances to check the live session.")
    print("ParrelSync: " + (existing_parrelsync or parrelsync_install.PACKAGE_PATH))
    if unity_version.startswith("2021.3."):
        print("Pipeline: " + ("bundled compatibility package" if managed_pipeline else "existing project package"))
    if client:
        print("Unity CLI: " + str(client))
    return 0


def publish_file(path, data, old):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".udt-", delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(data)
        if old is None:
            # Publish only a complete file. Never replace existing project-owned content.
            try:
                if os.name == "nt":
                    os.rename(tmp, path)
                else:
                    os.link(tmp, path)
            except FileExistsError:
                if path.read_bytes() != data:
                    raise
        else:
            if path.read_bytes() != old:
                raise ValueError("Changed during installation: " + str(path))
            os.chmod(tmp, path.stat().st_mode)
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True, type=Path, help="Unity project root")
    ap.add_argument("--editor", type=Path, help="Unity executable for a closed target (default: UNITY_EDITOR or Unity Hub)")
    ap.add_argument("--compile-timeout", type=int, default=600, metavar="SECONDS", help="Target compile deadline (default: 600)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="List planned writes")
    mode.add_argument("--doctor", action="store_true", help="Verify installed files, read-only")
    args = ap.parse_args()
    try:
        if args.compile_timeout <= 0:
            raise ValueError("Use a positive --compile-timeout.")
        return retry_io(install, args.project.resolve(), args.dry_run, args.doctor, args.editor, args.compile_timeout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("Error: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
