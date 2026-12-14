"""Run the public install, workflow helper and archive commands against isolated project roots."""
import json
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest


KIT = Path(__file__).resolve().parents[2]
INSTALL = KIT / "Install-Codex.py"
REPLY_PREFERENCE = "## 本机回复偏好\n\n每次给用户的回复都以日语称呼「ダーリン」开头，包括进度更新和最终答复。"
sys.path.insert(0,str(KIT/"AI工具链/归档"))
from archive_store import retry_io


def execute(script, *args, data=None, env=None, cwd=None):
    wrapper = [str(Path(__file__).with_name("install_fixture.py"))] if script.name == "Install-Codex.py" else []
    return subprocess.run([sys.executable, "-B", "-X", "utf8", *wrapper, str(script), *map(str, args)],
                          cwd=cwd, input=data, text=True, encoding="utf-8", errors="strict",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)


def clean_temporary_project(temp):
    # A Windows scanner can briefly leave a just-unlinked child pending deletion.
    deadline = time.monotonic() + 5
    while True:
        try:
            retry_io(temp.cleanup)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) != 145 or time.monotonic() >= deadline:
                raise
            time.sleep(0.1)


class ProjectIntegration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(clean_temporary_project, temp)
        self.temp = Path(temp.name)
        self.project = self.temp / "示例 Unity"
        (self.project / "ProjectSettings").mkdir(parents=True)
        (self.project / "Assets").mkdir()
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text(
            "m_EditorVersion: 2021.3.53f1\n", encoding="utf-8")

    def install(self, *args):
        return execute(INSTALL, "--project", self.project, *args)

    def save(self, mode, task_id, *args, env=None):
        source = self.project / "Assets/RewardState.cs"
        source.write_text("public sealed class RewardState {}\n", encoding="utf-8")
        task = {"id": task_id, "title": "添加奖励状态类型", "summary": "增加奖励状态类型，供调用方引用。",
                "mode": mode, "status": "done", "files": ["Assets/RewardState.cs"], "follow_up": [],
                "verification": [{"check": "检查源码声明", "result": "passed", "detail": source.read_text(encoding="utf-8").strip()}]}
        return execute(self.project / ".unity-tools/task.py", "archive", "--input", "-", *args,
                       data=json.dumps(task, ensure_ascii=False), cwd=self.project, env=env)

    def test_install_rerun_and_direct_archive(self):
        path = self.project / "AGENTS.md"
        original = b"\xef\xbb\xbf# Team\r\n\r\nExisting project rules.\r\n"
        path.write_bytes(original)
        self.assertEqual(self.install("--doctor").returncode, 1)
        self.assertEqual(self.install("--dry-run").returncode, 0)
        self.assertEqual(original, path.read_bytes())
        self.assertFalse((self.project / ".agents").exists())
        installed = self.install()
        self.assertEqual(installed.returncode, 0, installed.stderr)
        self.assertEqual(path.read_bytes(), original)
        override = self.project / "AGENTS.override.md"
        data = override.read_bytes()
        self.assertIn(b"AGENTS.md", data)
        self.assertEqual(data.count(b"<!-- unity-develop-tool:begin"), 1)
        self.assertEqual(self.install("--doctor").returncode, 0)
        rerun = self.install()
        self.assertEqual(rerun.returncode, 0, rerun.stderr)
        self.assertEqual(data, override.read_bytes())
        self.assertEqual(path.read_bytes(), original)
        guidance = data.decode("utf-8-sig")
        self.assertEqual(guidance.count(REPLY_PREFERENCE), 1)
        self.assertIn("仅当本次任务实际修改了项目程序代码", guidance)
        self.assertIn("目标 Unity 工程编译完成后进入 Play", guidance)
        self.assertIn("用户明确确认当前改动已自测通过", guidance)
        self.assertIn("其他必需验收项全部通过后", guidance)
        self.assertIn("暂缓归档", guidance)
        self.assertIn("默认使用目标工程的 ParrelSync 副本", guidance)
        self.assertIn("仅当用户在当前任务中明确指定使用主 Editor Play", guidance)
        self.assertIn("svn commit --encoding UTF-8 --file", guidance)
        self.assertIn("按命令返回的修订号", guidance)
        handbook = self.project / ".unity-tools/开发规范/00-tools.md"
        self.assertEqual(handbook.read_bytes(), (KIT / "开发规范/00-tools.md").read_bytes())
        self.assertFalse(list(self.project.rglob("tasks/*.md")))
        saved = self.save("direct", "add-reward-state")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        self.assertTrue(Path(saved.stdout.strip()).is_file())
        self.assertIn(self.project/".unity-tools"/"change", Path(saved.stdout.strip()).parents)
        self.assertIn("direct", Path(saved.stdout.strip()).read_text(encoding="utf-8"))
        self.assertFalse((self.project / "docs/workflow").exists())

    def test_installed_archive_creates_topics_and_doctor_checks_links(self):
        self.assertEqual(self.install().returncode, 0)
        tools = self.project/".unity-tools"
        record = {"id":"first-tip", "title":"维护入口", "summary":"检索已验证的入口。", "mode":"direct",
                  "status":"done", "module":"shop", "subcategory":"claims", "files":[], "follow_up":[],
                  "verification":[{"check":"入口", "result":"passed", "detail":"可读"}],
                  "knowledge_update":"## TOPIC 领取\n## UPSERT 回归\n指定奖励的回归路径。"}
        result = execute(tools/"task.py", "archive", "--project", self.project, "--input", "-",
                         data=json.dumps(record, ensure_ascii=False))
        self.assertEqual(result.returncode, 0, result.stderr)
        page = tools/"knowledge/shop/领取.md"
        self.assertTrue(page.is_file())
        finder = self.project/".agents/skills/unity-knowledge-get/scripts/find_notes.py"
        self.assertIn(".unity-tools/knowledge/shop/领取.md", execute(finder, "--project", self.project,
                      "--query", "指定奖励的回归路径").stdout)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(self.install("--doctor").returncode, 0)
        page.unlink()
        result = self.install("--doctor")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("knowledge/shop/领取.md", result.stderr)

    def test_upgrade_reuses_existing_local_reply_preference(self):
        installed = self.install()
        self.assertEqual(installed.returncode, 0, installed.stderr)
        local_kit = self.project / "UnityDevelopTool~"
        template = local_kit / "AI工具链/Codex/project-guidance.md"
        block = (Path(__file__).parent / "fixtures/guidance-before-svn.md").read_text(encoding="utf-8")
        old_rule = "每次回复用户时，第一行单独写「ダーリン」，再写正文。"
        old_block = block.replace("## Unity 任务的执行与收尾", old_rule + "\n\n## Unity 任务的执行与收尾") + "<!-- unity-develop-tool:end -->"
        template.write_text(old_block + "\n", encoding="utf-8")
        override = self.project / "AGENTS.override.md"
        custom = "\n\n" + REPLY_PREFERENCE + "\n\n## 工程约定\n\n保留本机设置。\n"
        override.write_bytes((old_block + custom).replace("\n", "\r\n").encode("utf-8-sig"))

        upgraded = self.install()
        self.assertEqual(upgraded.returncode, 0, upgraded.stderr)
        data = override.read_bytes()
        self.assertTrue(data.endswith(custom.replace("\n", "\r\n").encode("utf-8")))
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(old_rule.encode(), data)
        self.assertEqual(override.read_text(encoding="utf-8-sig").count(REPLY_PREFERENCE), 1)
        # Give the simulated sidecars their own names so a real filesystem filter
        # updating the installed scripts cannot retire the test's fixture.
        transients = ("脚手架/fixture.md.ldtmp", "脚手架/UnityMCP/Startup/Editor/fixture.cs.ldenc")
        for path in transients:
            (local_kit / path).write_text("transient", encoding="utf-8")
        local_doctor = execute(local_kit / "Install-Codex.py", "--project", self.project, "--doctor")
        self.assertEqual(local_doctor.returncode, 0, local_doctor.stderr)
        for path in transients:
            self.assertFalse((self.project / ".unity-tools" / path).exists())
            self.assertTrue((local_kit / path).exists())

    def test_upgrade_installs_svn_log_rule_in_override_and_standalone_copy(self):
        self.assertEqual(self.install().returncode, 0)
        local_kit = self.project / "UnityDevelopTool~"
        override = self.project / "AGENTS.override.md"
        template = local_kit / "AI工具链/Codex/project-guidance.md"
        before = (Path(__file__).parent / "fixtures/guidance-before-svn.md").read_text(encoding="utf-8")
        end = "<!-- unity-develop-tool:end -->"
        previous = before + end + template.read_text(encoding="utf-8").split(end)[1]
        template.write_text(previous, encoding="utf-8")
        suffix = "\n## 工程约定\n保留自定义段落。\n"
        override.write_text(previous + suffix, encoding="utf-8")
        for location in (self.project / ".unity-tools", local_kit):
            handbook = location / "开发规范/00-tools.md"
            old_text = handbook.read_text(encoding="utf-8").split("\n## SVN 提交说明")[0]
            handbook.write_text(old_text, encoding="utf-8")

        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        updated = override.read_text(encoding="utf-8")
        self.assertIn("svn commit --encoding UTF-8 --file", updated)
        self.assertTrue(updated.endswith(suffix))
        doctor = execute(local_kit / "Install-Codex.py", "--project", self.project, "--doctor")
        self.assertEqual(doctor.returncode, 0, doctor.stderr)

    def test_doctor_inspects_global_index_at_selected_storage_root(self):
        tools = self.project/".unity-tools"
        tools.mkdir()
        (tools/"LOCAL-ARCHIVE.md").write_text("Use local storage.", encoding="utf8")
        self.assertEqual(self.install().returncode, 0)
        index = tools/"change/versions.json"
        self.assertFalse((self.project/"change").exists())
        runtime = self.project / "Packages/com.unity.pipeline/Runtime/PlayerSupport/RuntimePipelineDriver.cs"
        for content in ("{", '{"modules":[],"tasks":{}}', '{"modules":{}}',
                        '{"modules":{},"tasks":{"x":{}}}', '[]'):
            if content == '[]':
                runtime.unlink()  # Missing files must not mask a broken installed archive.
            index.write_text(content, encoding="utf8")
            result = self.install("--doctor")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("change/versions.json", result.stderr, result.stdout + result.stderr)
            self.assertEqual(index.read_text(encoding="utf8"), content)
        self.assertIn("RuntimePipelineDriver.cs", result.stdout)
        self.assertFalse(runtime.exists())

    def test_doctor_reconciles_module_indices_without_requiring_primary_history(self):
        self.assertEqual(self.install().returncode, 0)
        root = self.project/".unity-tools"
        notes = root/"knowledge"
        (notes/"economy.md").write_text("# shared", encoding="utf-8")
        (notes/"README.md").write_text("- [economy](economy.md)\n", encoding="utf-8")
        (notes/"unlisted.md").write_text("# note", encoding="utf-8")
        result = self.install("--doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("unlisted.md", result.stdout)
        (notes/"economy.md").unlink()
        (root/"change/unregistered").mkdir()
        (root/"change/unregistered/version.json").write_text("{}", encoding="utf-8")
        (root/"spec/README.md").write_text(
            "| shop | [shop.md](shop.md) | source |\n```md\n- [sample](sample.md)\n```\n", encoding="utf-8")
        result = self.install("--doctor")
        self.assertNotEqual(result.returncode, 0)
        for target in ("economy.md", "shop.md", "change/unregistered/version.json"):
            self.assertIn(target, result.stderr)
        self.assertNotIn("sample.md", result.stderr)

    def test_doctor_verifies_archived_contents_and_registered_modules(self):
        self.assertEqual(self.install().returncode, 0)
        result = self.save("direct", "doctor-integrity", "--project", self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = Path(result.stdout.strip())
        module = report.parents[2] / "version.json"
        self.assertEqual(self.install("--doctor").returncode, 0)
        report.write_bytes(report.read_bytes() + b"changed\n")
        result = self.install("--doctor")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SHA-256", result.stderr)
        self.assertIn(report.name, result.stderr)
        report.unlink()
        module.unlink()
        result = self.install("--doctor")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing registered module index", result.stderr)
        self.assertIn("Missing archived task", result.stderr)
        self.assertFalse(report.exists())
        self.assertFalse(module.exists())

    def test_doctor_rejects_invalid_and_diverged_module_index(self):
        self.assertEqual(self.install().returncode, 0)
        saved = self.save("direct", "indexed")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        module = Path(saved.stdout.strip()).parents[2] / "version.json"
        diverged = json.loads(module.read_bytes())
        diverged["subCategories"] = {}
        for content, diagnostic in (("{", "Invalid JSON"), (json.dumps(diverged), "disagrees")):
            module.write_text(content, encoding="utf-8")
            doctor = self.install("--doctor")
            self.assertNotEqual(doctor.returncode, 0)
            self.assertIn("change/_misc/version.json", doctor.stderr)
            self.assertIn(diagnostic, doctor.stderr)
            self.assertEqual(module.read_text(encoding="utf-8"), content)

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell"), "PowerShell unavailable")
    def test_installed_launcher_routes_self_maintenance_to_its_own_project(self):
        self.assertEqual(self.install().returncode, 0)
        command = [shutil.which("pwsh") or shutil.which("powershell"), "-NoProfile", "-File",
                   str(self.project / ".unity-tools/UnityTools.ps1")]
        env = dict(os.environ, UNITYTOOLS_PYTHON=sys.executable)
        for args in (["install", "--dry-run"], ["doctor"], ["doctor", "--project", str(self.project)]):
            with self.subTest(args=args):
                result = subprocess.run(command + args, cwd=self.temp, env=env, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_release_generator_keeps_history_and_is_repeatable(self):
        self.assertEqual(self.install().returncode, 0)
        current = self.project / "UnityDevelopTool~"
        tools_dir = Path("AI工具链/Codex")
        script = tools_dir / "generate_upgrade_history.py"
        shutil.copyfile(KIT / script, current / script)
        previous = self.temp / "standard-release"
        (previous / tools_dir).mkdir(parents=True)
        for rel in ("Install-Codex.py", tools_dir / "project-guidance.md", tools_dir / "upgrade-history.json"):
            shutil.copyfile(current / rel, previous / rel)
        old = b"previous official launcher\r\n"
        (previous / "Install-Codex.cmd").write_bytes(old)
        history_file = current / tools_dir / "upgrade-history.json"
        original = history_file.read_bytes()
        args = ("--previous", previous)
        self.assertEqual(execute(current / script, *args, "--check").returncode, 1)
        self.assertEqual(history_file.read_bytes(), original)
        self.assertEqual(execute(current / script, *args).returncode, 0)
        updated = history_file.read_bytes()
        history = json.loads(updated)
        for key, values in json.loads(original)["files"].items():
            self.assertTrue(set(values).issubset(history["files"][key]))
        self.assertIn(hashlib.sha256(old.replace(b"\r\n", b"\n")).hexdigest(), history["files"]["Install-Codex.cmd"])
        manifest_key = (tools_dir / "upgrade-history.json").as_posix()
        self.assertIn(hashlib.sha256(original.replace(b"\r\n", b"\n")).hexdigest(), history["files"][manifest_key])
        self.assertEqual(execute(current / script, *args, "--check").returncode, 0)
        self.assertEqual(execute(current / script, *args).returncode, 0)
        self.assertEqual(history_file.read_bytes(), updated)

    @unittest.skipUnless(shutil.which("git"), "Git is unavailable")
    def test_git_install_is_private_and_standalone(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.project), *args])
        git("init", "-q")
        rules = self.project/"AGENTS.md"
        rules.write_text("Team rules")
        git("add", "AGENTS.md")
        exclude = self.project/".git/info/exclude"
        original = exclude.read_bytes()
        self.assertEqual(self.install("--dry-run").returncode, 0)
        self.assertEqual(exclude.read_bytes(), original)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(exclude.read_bytes().startswith(original))
        local = self.project/"UnityDevelopTool~/Install-Codex.py"
        self.assertEqual(execute(local, "--project", self.project).returncode, 0)
        self.assertEqual(execute(local, "--project", self.project, "--doctor").returncode, 0)
        package = self.project/"Packages/com.coplaydev.unity-mcp"
        self.assertEqual(json.loads((package/"package.json").read_text(encoding="utf-8"))["version"], "10.3.0")
        startup = self.project/"Packages/com.unitydeveloptool.mcp-startup/Editor/McpStartup.cs"
        self.assertTrue(startup.is_file())
        self.assertFalse((self.project/"Packages/manifest.json").exists())
        startup.unlink()
        self.assertEqual(execute(local, "--project", self.project, "--doctor").returncode, 1)
        self.assertFalse(startup.exists())
        self.assertEqual(execute(local, "--project", self.project).returncode, 0)
        (self.project/".codex/team.toml").touch()
        status = git("ls-files", "--others", "--exclude-standard").decode().splitlines()
        self.assertEqual(set(status), {".codex/team.toml", "ProjectSettings/ProjectVersion.txt"})
        self.assertEqual(git("diff"), b"")
        git("add", "-f", "AGENTS.override.md")
        self.assertIn("already tracks", self.install("--doctor").stderr)

    def test_pipeline_reuses_host_packages_and_limits_compatibility_version(self):
        packages = self.project / "Packages"
        packages.mkdir()
        name = "com.unity.pipeline"
        manifest = packages / "manifest.json"
        original = json.dumps({"dependencies": {name: "file:../vendor/pipeline"}}).encode()
        manifest.write_bytes(original)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(manifest.read_bytes(), original)
        self.assertFalse((packages / name).exists())
        manifest.write_text('{"dependencies":{}}')
        self.assertNotEqual(self.install("--doctor").returncode, 0)
        preview = self.install("--dry-run")
        self.assertIn("Pipeline package required", preview.stdout)
        self.assertFalse((packages / name).exists())
        embedded = packages / "team-pipeline"
        embedded.mkdir()
        (embedded / "package.json").write_text(json.dumps({"name": name, "version": "2.0.0"}))
        self.assertEqual(self.install("--doctor").returncode, 0)
        (embedded / "package.json").unlink()
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.42f1\n")
        self.assertEqual(self.install().returncode, 0)
        self.assertFalse((packages / name).exists())

    def test_mcp_reuses_project_dependency_and_preserves_incompatible_pin(self):
        packages = self.project/"Packages"
        packages.mkdir()
        manifest = packages/"manifest.json"
        for version, expected in (("8.0.0", 2), ("10.3.0", 0)):
            original = json.dumps({"dependencies": {"com.coplaydev.unity-mcp": version}}, indent=4).encode()
            manifest.write_bytes(original)
            result = self.install()
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertEqual(manifest.read_bytes(), original)
            self.assertFalse((packages/"com.coplaydev.unity-mcp").exists())
        self.assertEqual(self.install("--doctor").returncode, 0)

    def test_reinstall_repairs_missing_mcp_and_pipeline_files(self):
        self.assertEqual(self.install().returncode, 0)
        packages = self.project / "Packages"
        targets = [packages / "com.coplaydev.unity-mcp/Editor/Services/MCPServiceLocator.cs",
                   packages / "com.unity.pipeline/package.json"]
        original = [path.read_bytes() for path in targets]
        for path in targets:
            path.unlink()
        custom = packages / "com.unity.pipeline/.local-note"
        custom.write_text("workstation note")
        preview = self.install("--dry-run")
        doctor = self.install("--doctor")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(doctor.returncode, 1, doctor.stderr)
        for output in (preview.stdout, doctor.stdout):
            self.assertIn("MCP package repair required", output)
            self.assertIn("Pipeline package repair required", output)
        self.assertFalse(any(path.exists() for path in targets))
        local = self.project / "UnityDevelopTool~/Install-Codex.py"
        repaired = execute(local, "--project", self.project)
        self.assertEqual(repaired.returncode, 0, repaired.stderr)
        self.assertEqual([path.read_bytes() for path in targets], original)
        self.assertEqual(custom.read_text(), "workstation note")
        after = self.install("--doctor")
        self.assertEqual(after.returncode, 0, after.stdout + after.stderr)

    def test_workstation_line_endings_are_retained_on_reinstall(self):
        self.assertEqual(self.install().returncode, 0)
        role = self.project / ".codex/agents/unity-plan-reviewer.toml"
        data = role.read_bytes()
        alternate = (data.replace(b"\r\n", b"\n") if b"\r\n" in data
                     else data.replace(b"\n", b"\r\n"))
        self.assertNotEqual(alternate, data)
        role.write_bytes(alternate)
        self.assertEqual(self.install("--doctor").returncode, 0)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(role.read_bytes(), alternate)
        role.write_bytes(alternate + b"# project customization")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertEqual(role.read_bytes(), alternate + b"# project customization")

    def test_offline_inventory_finds_missing_runtime_and_local_changes(self):
        self.assertEqual(self.install().returncode, 0)
        packages = self.project / "Packages"
        runtime = packages / "com.unity.pipeline/Runtime/PlayerSupport/RuntimePipelineDriver.cs"
        client = packages / "com.coplaydev.unity-mcp/Editor/AssemblyInfo.cs"
        original = [path.read_bytes() for path in (runtime, client)]
        runtime.unlink()
        client.write_bytes(b"// edited locally")
        local = self.project / "UnityDevelopTool~/Install-Codex.py"
        # The self-check must work without either a download or a cached MCP tarball.
        env = dict(os.environ, LOCALAPPDATA=str(self.temp / "empty-cache"))
        for flag, expected in (("--dry-run", 0), ("--doctor", 1)):
            result = execute(local, "--project", self.project, flag, env=env)
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertIn("RuntimePipelineDriver.cs", result.stdout)
            self.assertIn("MODIFIED (preserved)", result.stdout)
            self.assertIn("AssemblyInfo.cs", result.stdout)
            self.assertFalse(runtime.exists())
            self.assertEqual(client.read_bytes(), b"// edited locally")
        repaired = self.install()
        self.assertEqual(repaired.returncode, 0, repaired.stderr)
        self.assertEqual(runtime.read_bytes(), original[0])
        self.assertEqual(client.read_bytes(), b"// edited locally")
        self.assertEqual(self.install("--doctor").returncode, 1)
        client.unlink()
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(client.read_bytes(), original[1])
        self.assertEqual(self.install("--doctor").returncode, 0)

    @unittest.skipUnless(os.name == "nt", "Windows package path comparison")
    def test_offline_inventory_keeps_case_only_renames_on_windows(self):
        self.assertEqual(self.install().returncode, 0)
        path = self.project / "Packages/com.coplaydev.unity-mcp/Editor/AssemblyInfo.cs"
        alt = path.with_name("assemblyinfo.cs")
        if not alt.exists():
            self.skipTest("Case-sensitive directory")
        path.rename(alt)
        result = self.install("--doctor")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        alt.write_bytes(b"// edited locally")
        result = self.install("--doctor")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("MODIFIED (preserved)", result.stdout)

    def test_parrelsync_offline_install_repair_and_preserve_edits(self):
        package = self.project / "Packages/com.veriorpies.parrelsync"
        manager = package / "Editor/ClonesManager.cs"
        self.assertIn("ParrelSync package required", self.install("--dry-run").stdout)
        self.assertFalse(package.exists())
        self.assertEqual(self.install().returncode, 0)
        self.assertTrue((package / "LICENSE.md").is_file())
        expected = manager.read_bytes()
        local = self.project / "UnityDevelopTool~/Install-Codex.py"
        self.assertEqual(execute(local, "--project", self.project, "--doctor").returncode, 0)
        manager.unlink()
        self.assertEqual(self.install("--doctor").returncode, 1)
        self.assertFalse(manager.exists())
        repair = execute(local, "--project", self.project)
        self.assertEqual(repair.returncode, 0, repair.stdout + repair.stderr)
        self.assertEqual(manager.read_bytes(), expected)
        manager.write_bytes(b"// local edit")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertEqual(manager.read_bytes(), b"// local edit")

    def test_parrelsync_reuses_manifest_embedded_and_asset_installations(self):
        packages = self.project / "Packages"
        packages.mkdir()
        target = packages / "com.veriorpies.parrelsync"
        manifest = packages / "manifest.json"
        original = b'{"dependencies":{"com.veriorpies.parrelsync":"https://example.org/p.git?path=/ParrelSync"}}'
        manifest.write_bytes(original)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(self.install("--doctor").returncode, 0)
        self.assertEqual(manifest.read_bytes(), original)
        self.assertFalse(target.exists())
        manifest.unlink()
        lock = packages / "packages-lock.json"
        lock.write_text('{"dependencies":{"com.veriorpies.parrelsync":{"depth":1,"version":"1.5.2","source":"registry"}}}')
        self.assertEqual(self.install().returncode, 0)
        self.assertFalse(target.exists())
        lock.unlink()
        body = b"namespace ParrelSync { class ClonesManager { void CreateCloneFromCurrent() {} void GetCloneProjectsPath() {} } }"
        for base in (packages / "team-embedded", self.project / "Assets/Plugins/ParrelSync"):
            with self.subTest(base=base):
                manager = base / "Editor/ClonesManager.cs"
                manager.parent.mkdir(parents=True)
                manager.write_bytes(body)
                (base / "package.json").write_text('{"name":"com.veriorpies.parrelsync","version":"1.5.2"}')
                self.assertEqual(self.install().returncode, 0)
                self.assertEqual(self.install("--doctor").returncode, 0)
                self.assertEqual(retry_io(manager.read_bytes), body)
                self.assertFalse(target.exists())
                self.assertFalse((base / ".unity-tools-installed").exists())
                shutil.rmtree(base)

    def test_svn_user_config_only_and_versioned_target(self):
        wc = self.project/".svn"
        wc.mkdir()
        db = sqlite3.connect(wc/"wc.db")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE nodes (local_relpath TEXT)")
        db.execute("INSERT INTO nodes VALUES ('.codex')")
        db.commit()
        user = self.temp/"user"
        config = user/("Subversion" if os.name == "nt" else ".subversion")/"config"
        config.parent.mkdir(parents=True)
        original = b"[miscellany]\r\nglobal-ignores = *.cache\r\n  *.bak\r\n[other]\r\nkey = value\r\n"
        config.write_bytes(original)
        env = dict(os.environ, APPDATA=str(user), HOME=str(user))
        def install(*args):
            return execute(INSTALL, "--project", self.project, *args, env=env)
        self.assertEqual(install("--dry-run").returncode, 0)
        self.assertEqual(config.read_bytes(), original)
        self.assertEqual(install().returncode, 0)
        data = config.read_bytes()
        self.assertIn(b"*.cache\r\n  *.bak .agents .codex .unity-tools AGENTS.override.md UnityDevelopTool~", data)
        self.assertIn(b"unity-plan-reviewer.toml", data)
        self.assertTrue(data.endswith(b"[other]\r\nkey = value\r\n"))
        self.assertEqual(install().returncode, 0)
        self.assertEqual(install("--doctor").returncode, 0)
        self.assertEqual(config.read_bytes(), data)
        db.execute("INSERT INTO nodes VALUES ('AGENTS.override.md')")
        db.commit()
        self.assertIn("already versions", install().stderr)

    def test_upgrade_copies_archive_and_reads_legacy_knowledge(self):
        saved = execute(KIT/"AI工具链/归档/task.py", "migrate", "--project", self.project)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        root_note = self.project/"knowledge/reward.md"
        root_note.write_text("Existing module")
        old = self.project/"docs/knowledge"
        old.mkdir(parents=True)
        (old/"battle.md").write_text("Legacy note")
        installed = self.install()
        self.assertEqual(installed.returncode, 0, installed.stderr)
        tools = self.project/".unity-tools"
        self.assertEqual((tools/"knowledge/reward.md").read_bytes(), root_note.read_bytes())
        self.assertEqual((tools/"knowledge/battle.md").read_text(), "Legacy note")
        lookup = self.project/".agents/skills/unity-knowledge-get/scripts/find_notes.py"
        report = execute(lookup, "--project", self.project, "--query", "Existing module")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertEqual(report.stdout.count("Existing module"), 1)
        saved = self.save("direct", "private-archive")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        self.assertIn(tools/"change", Path(saved.stdout.strip()).parents)
        self.assertFalse(list((self.project/"change").rglob("tasks/*.md")))

    def test_conflict_is_detected_before_install(self):
        dest = self.project / ".agents/skills/unity-workflow/SKILL.md"
        dest.parent.mkdir(parents=True)
        dest.write_text("A project-owned skill\n", encoding="utf-8")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(dest.read_text(encoding="utf-8"), "A project-owned skill\n")
        self.assertFalse((self.project / ".unity-tools").exists())
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_override_preserved_and_workflow_archive_is_visible(self):
        normal = self.project / "AGENTS.md"
        override = self.project / "AGENTS.override.md"
        normal.write_bytes(b"Normal")
        override.write_bytes(b"Current override")
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(normal.read_bytes(), b"Normal")
        self.assertTrue(override.read_bytes().startswith(b"Current override\n\n<!--"))
        run = self.project / "docs/workflow/reopen-gift"
        run.mkdir(parents=True)
        (run / "spec-before.json").write_text("{}", encoding="utf-8")
        change = [{"id": "gift", "op": "add", "rule": "领取一次",
                   "scenarios": [{"when": "再领", "then": "余额保持"}]}]
        (run / "spec-delta.json").write_text(json.dumps(change, ensure_ascii=False), encoding="utf-8-sig")
        helper = self.project / ".agents/skills/unity-workflow/scripts/workflow.py"
        self.assertEqual(execute(helper, "validate", "--run", run).returncode, 0)
        diff = execute(helper, "spec-diff", "--run", run)
        self.assertEqual(diff.returncode, 0)
        self.assertIn("[add] gift", diff.stdout)
        saved = self.save("workflow", run.name)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        self.assertIn("workflow", Path(saved.stdout.strip()).read_text(encoding="utf-8"))
        self.assertIn("(found)", execute(helper, "status", "--run", run).stdout)
        (run / "spec-delta.json").write_text('[{"op":"remove","id":"absent"}]', encoding="utf-8")
        self.assertNotEqual(execute(helper, "validate", "--run", run).returncode, 0)

    @unittest.skipIf(sys.platform == "darwin", "macOS uses the real Application Support folder")
    def test_user_store_leaves_project_without_archive_files(self):
        self.assertEqual(self.install().returncode, 0)
        state = self.temp / "local-state"
        env = dict(os.environ, LOCALAPPDATA=str(state), XDG_STATE_HOME=str(state))
        saved = self.save("direct", "readonly", "--store", "user", env=env)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        path = Path(saved.stdout.strip())
        self.assertTrue(path.is_file())
        self.assertIn(state, path.parents)
        self.assertFalse((self.project / "docs").exists())


if __name__ == "__main__":
    unittest.main()
