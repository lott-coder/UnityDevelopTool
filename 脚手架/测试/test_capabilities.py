"""Exercise the migrated, independently callable capabilities in a real temporary checkout."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[2]
AI = ROOT / "AI工具链"
sys.path.insert(0,str(AI/"归档"))
from archive_store import retry_io


def cli(script, *args):
    wrapper = [str(Path(__file__).with_name("install_fixture.py"))] if script.name == "Install-Codex.py" else []
    return subprocess.run([sys.executable, "-B", "-X", "utf8", *wrapper, str(script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", timeout=15)


class Capabilities(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(retry_io,folder.cleanup)
        self.temp = Path(folder.name)
        self.project = self.temp / "测试 工程"
        (self.project/"ProjectSettings").mkdir(parents=True)
        (self.project/"Assets").mkdir()
        (self.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.53f1\n")
        self.lock = AI/"mcp-lock/editor_lease.py"

    def lease_args(self, op, *args):
        return [op, "--project", str(self.project), "--state-dir", str(self.temp/"state"), *args]

    def lease(self, op, *args, expected=0):
        result = cli(self.lock, *self.lease_args(op, *args))
        self.assertEqual(result.returncode, expected, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_content_is_installed_and_independent(self):
        report = cli(ROOT/"Install-Codex.py", "--project", self.project)
        self.assertEqual(report.returncode, 0, report.stderr)
        catalog = json.loads((AI/"Codex/catalog.json").read_text(encoding="utf-8"))
        self.assertNotIn("experience-reviewer", catalog["agents"])
        self.assertEqual({p.stem for p in (self.project/".codex/agents").glob("*.toml")},
                         set(catalog["agents"].values()))
        for role in catalog["agents"].values():
            self.assertEqual((self.project/".codex/agents"/(role+".toml")).read_bytes(),
                             (AI/"agents"/(role+".toml")).read_bytes())
        for skill in catalog["skills"].values():
            self.assertTrue((self.project/".agents/skills"/skill/"SKILL.md").is_file())
        for folder in ("开发规范","设计文档","系统设计","脚手架"):
            self.assertTrue((self.project/".unity-tools"/folder/"README.md").is_file())
        pipeline = self.project / ".unity-tools/脚手架/UnityCLI"
        self.assertTrue((pipeline / "UnityCLI.ps1").is_file())
        self.assertTrue((pipeline / "Install-UnityCLI.ps1").is_file())
        (bundle,) = pipeline.glob("com.unity.pipeline-*.tgz")
        with tarfile.open(bundle) as archive:
            package = json.load(archive.extractfile("package/package.json"))
        self.assertEqual(package["name"], "com.unity.pipeline")
        self.assertEqual(package["unity"], "2021.3")
        self.assertEqual(bundle.name, f"com.unity.pipeline-{package['version']}.tgz")
        installed_package = self.project / "Packages/com.unity.pipeline/package.json"
        self.assertEqual(json.loads(installed_package.read_text(encoding="utf-8")), package)
        self.assertFalse((self.project/"docs/workflow").exists())
        self.assertEqual(cli(ROOT/"Install-Codex.py", "--project", self.project, "--doctor").returncode, 0)
        rolefile = self.project/".codex/agents/unity-plan-reviewer.toml"
        rolefile.write_text("# team-owned")
        self.assertNotEqual(cli(ROOT/"Install-Codex.py", "--project", self.project).returncode, 0)
        self.assertEqual(rolefile.read_text(), "# team-owned")

    def test_project_facts_keep_scene_order_and_separate_declared_from_locked(self):
        (self.project/"Packages").mkdir()
        key = "com.unity.test-framework"
        for filename, entry in [("manifest.json", "1.1.33"), ("packages-lock.json", {"version":"1.1.34"})]:
            (self.project/"Packages"/filename).write_text(json.dumps({"dependencies":{key:entry}}))
        (self.project/"ProjectSettings/EditorBuildSettings.asset").write_text(
            "EditorBuildSettings:\n  m_Scenes:\n  - enabled: 1\n    path: Assets/Start.unity\n"
            "  - enabled: 0\n    path: Assets/Test.unity\n  - enabled: 1\n    path: Assets/Game.unity\n  m_configObjects: {}\n")
        before = sorted(self.project.rglob("*"))
        report = cli(AI/"skills/unity-project-setup/scripts/inspect_project.py", "--project", self.project)
        self.assertEqual(report.returncode, 0, report.stderr)
        facts = json.loads(report.stdout)
        self.assertEqual(facts["enabledBuildSettingsScenes"], ["Assets/Start.unity","Assets/Game.unity"])
        self.assertEqual(facts["relevantPackages"][key], {"declared":"1.1.33","resolved":"1.1.34"})
        self.assertEqual(before, sorted(self.project.rglob("*")))

    def test_knowledge_search_separates_history_and_exact_path(self):
        folder = self.project/"docs/task-archive"
        folder.mkdir(parents=True)
        (folder/"old.md").write_text("旧版本周期", encoding="utf-8")
        (self.project/"docs/current.md").write_text("现在的周期", encoding="utf-8")
        fn = AI/"skills/unity-knowledge-get/scripts/find_notes.py"
        base = ("--project", self.project)
        first = cli(fn, *base, "--query", "周期")
        self.assertEqual(first.returncode, 0)
        self.assertIn("current.md:1", first.stdout)
        self.assertNotIn("old.md", first.stdout)
        self.assertIn("old.md", cli(fn, *base, "--query", "周期", "--history").stdout)
        self.assertIn("现在的周期", cli(fn, *base, "--file", "docs/current.md").stdout)
        self.assertEqual(cli(fn, *base, "--file", "../outside.md").returncode, 2)

    def test_inventory_finds_team_scripts_and_declared_packages(self):
        tables = self.temp / "Tables"
        tables.mkdir()
        (tables / "导出数据表.bat").touch()
        (tables / "gen_json.bat").touch()
        (tables / "data.xlsx").touch()
        custom = self.project / "策划"
        custom.mkdir()
        (custom / "任务.xlsm").touch()
        (self.project / "Packages").mkdir()
        (self.project / "Packages/manifest.json").write_text(json.dumps({"dependencies": {
            "team.assets": "file:../private-location", "com.unity.modules.audio": "1.0.0"}}))
        fn = AI / "skills/unity-project-setup/scripts/inspect_project.py"
        args = ("--project", self.project, "--table-dir", custom)
        standalone = json.loads(cli(fn, *args).stdout)
        self.assertEqual(standalone["projectFiles"], ["策划/任务.xlsm"])
        (self.temp / ".svn").mkdir()
        report = cli(fn, *args, "--table-dir", tables)
        self.assertEqual(report.returncode, 0, report.stderr)
        data = json.loads(report.stdout)
        self.assertCountEqual(data["projectFiles"], ["../Tables/gen_json.bat", "../Tables/导出数据表.bat", "策划/任务.xlsm"])
        self.assertEqual(data["relevantPackages"], {"team.assets": {"declared": "(local or repository reference)", "resolved": None}})
        self.assertNotIn("private-location", report.stdout)

    def test_selected_team_notes_are_scoped_and_searched_first(self):
        docs = self.project / "docs"
        docs.mkdir()
        (docs / "说明.md").write_text("团队规则", encoding="utf-8")
        other = self.temp / "Tables"
        other.mkdir()
        note = other / "配表.txt"
        note.write_text("团队规则\n读表入口", encoding="gb18030")
        (other / "额外.txt").write_text("团队规则", encoding="utf-16")
        fn = AI / "skills/unity-knowledge-get/scripts/find_notes.py"
        args = ("--project", self.project)
        result = cli(fn, *args, "--query", "团队规则", "--source", "../Tables/配表.txt",
                     "--source", "../Tables", "--source", "docs")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["../Tables/配表.txt:1: 团队规则", "../Tables/额外.txt:1: 团队规则", "docs/说明.md:1: 团队规则"])
        self.assertEqual(cli(fn, *args, "--file", "../Tables/配表.txt").returncode, 2)
        self.assertIn("读表入口", cli(fn, *args, "--file", "../Tables/配表.txt", "--source", "../Tables").stdout)
        self.assertEqual(cli(fn, *args, "--query", "读表入口").returncode, 1)

    def test_lease_isolated_by_project_and_checked_by_owner(self):
        owner = self.lease("acquire","--task","a","--ttl","30")
        token = owner["token"]
        self.assertTrue(self.lease("acquire","--task","b",expected=1)["busy"])
        self.lease("release","--token","wrong",expected=2)
        self.assertNotIn(token, json.dumps(self.lease("status")))
        self.lease("report","--token",token,"--state","started")
        self.assertEqual(self.lease("status")["reportedPlay"],"started")
        self.lease("renew","--token",token)
        other = self.temp/"other"
        (other/"ProjectSettings").mkdir(parents=True)
        (other/"ProjectSettings/ProjectVersion.txt").touch()
        self.assertEqual(cli(self.lock,"acquire","--task","other","--state-dir",self.temp/"state",
                             "--project",other).returncode,0)
        self.lease("release","--token",token)

    def test_waiter_takes_expired_lease_and_old_token_cannot_release(self):
        old = self.lease("acquire","--task","first","--ttl","1")
        newer = self.lease("acquire","--task","second","--wait","5")
        self.assertNotEqual(old["token"], newer["token"])
        self.lease("release","--token",old["token"],expected=2)
        self.lease("release","--token",newer["token"])

    def test_queue_is_fifo(self):
        old = self.lease("acquire","--task","holder")
        waiters = []
        try:
            for label in ("first","second"):
                cmd = [sys.executable,"-B","-X","utf8",str(self.lock),
                       *self.lease_args("acquire","--task",label,"--wait","8")]
                p = subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                waiters.append(p)
                stop = time.monotonic() + 4
                while label not in self.lease("status")["queue"]:
                    self.assertLess(time.monotonic(), stop)
                    time.sleep(.02)
            self.lease("release","--token",old["token"])
            for p in waiters:
                received, errors = p.communicate(timeout=5)
                self.assertEqual(p.returncode,0, errors)
                self.lease("release","--token",json.loads(received)["token"])
        finally:
            for p in waiters:
                if p.poll() is None:
                    p.kill()
                p.communicate()


if __name__ == "__main__":
    unittest.main()
