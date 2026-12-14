"""Exercise verdicts that would otherwise turn skipped tests or broken reports into a pass."""
from contextlib import redirect_stderr, redirect_stdout
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
from threading import Barrier
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET


script = Path(__file__).resolve().parents[1] / "验收/run_unity_tests.py"
spec = importlib.util.spec_from_file_location("udt_test_runner", script)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerResults(unittest.TestCase):
    def verdict(self, xml, assemblies=()):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "results.xml"
            path.write_text(xml, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                return runner.inspect_xml(path, assemblies)

    def test_each_expected_assembly_needs_a_passing_descendant(self):
        xml = ('<test-run result="Passed"><test-suite type="Assembly" name="Other.Tests.dll">'
               '<test-case result="Passed"/></test-suite>'
               '<test-suite type="Assembly" fullname="C:\\build\\Game.Tests.dll">'
               '<test-suite type="TestFixture"><test-case result="Skipped"/></test-suite>'
               '</test-suite></test-run>')
        with self.assertRaisesRegex(ValueError, "Game.Tests, Missing.Tests"):
            self.verdict(xml, ["Other.Tests", "Game.Tests", "Missing.Tests"])
        with self.assertRaisesRegex(ValueError, "Game.Tests"):
            self.verdict('<test-run result="Skipped"/>', ["Game.Tests"])
        self.assertEqual(self.verdict(xml.replace("Skipped", "Passed"), ["other.tests", "Game.Tests"]), 0)

    def test_passed_and_skipped_counts_can_coexist(self):
        self.assertEqual(self.verdict('<test-run result="Passed"><test-case result="Passed"/>'
                                      '<test-case result="Skipped"/></test-run>'), 0)

    def test_failed_suite_or_case_returns_failure(self):
        for root, case in (("Failed", "Passed"), ("Failed", "Failed"), ("Passed", "Failed")):
            self.assertEqual(self.verdict('<test-run result="{}"><test-case result="{}"/>'
                                          '</test-run>'.format(root, case)), 1)

    def test_zero_all_skipped_inconclusive_and_broken_xml_never_pass(self):
        for xml in ('<test-run result="Passed"/>', '<test-run result="Passed"><test-case result="Skipped"/></test-run>',
                    '<test-run result="Inconclusive"><test-case result="Inconclusive"/></test-run>', '<other/>'):
            with self.assertRaises(ValueError):
                self.verdict(xml)
        with self.assertRaises(ET.ParseError):
            self.verdict("<test-run")


class EditorLogResults(unittest.TestCase):
    conversion = "ExecutionEngineException: String conversion error: Illegal byte sequence\n"
    stack = ("  at System.Reflection.Assembly.GetName ()\n"
             "  at Unity.Pipeline.RuntimePipelineDriver.ShouldScanForCodeReload (Assembly assembly)\n")

    def invoke(self, log, *, strict=False, result="Passed", exit_code=0):
        with tempfile.TemporaryDirectory() as temp:
            def execute(cmd, timeout):
                if log is not None:
                    Path(cmd[cmd.index("-logFile") + 1]).write_bytes(log.encode("utf-8-sig"))
                path = Path(cmd[cmd.index("-testResults") + 1])
                path.write_text(f'<test-run result="{result}"><test-case result="{result}"/></test-run>')
                return SimpleNamespace(returncode=exit_code)

            argv = ["unity-test", "--project", temp, "--platform", "PlayMode", "--editor", "Unity"]
            if strict:
                argv.append("--strict-log")
            with patch("sys.argv", argv), patch.object(runner, "check_editor", return_value="2021"), \
                    patch.object(runner, "test_project") as project, \
                    patch.object(runner.subprocess, "run", side_effect=execute), \
                    redirect_stderr(io.StringIO()) as errors, redirect_stdout(io.StringIO()):
                project.return_value.__enter__.return_value = Path(temp)
                status = runner.main()
                return status, errors.getvalue()

    def test_known_pipeline_and_other_exceptions_are_separate_and_counted_once(self):
        log = (self.conversion + self.stack) * 2 + "System.NullReferenceException: private data\n"
        status, report = self.invoke(log)
        self.assertEqual(status, 0)
        self.assertIn("known Pipeline string conversion exception x2 (first line 1", report)
        self.assertIn("other exceptions x1 (first line 7, System.NullReferenceException)", report)
        self.assertNotIn("private data", report)
        self.assertEqual(self.invoke(self.conversion + self.stack, strict=True)[0], 2)

    def test_unrelated_stack_and_incomplete_conversion_stay_unknown(self):
        log = (self.conversion + "  at Game.Other ()\n\n" + self.stack
               + "Unhandled Exception: Foo.BarException: another issue\n" + self.conversion)
        status, report = self.invoke(log, strict=True)
        self.assertEqual(status, 2)
        self.assertIn("other exceptions x3", report)
        self.assertNotIn("known Pipeline", report)

    def test_strict_mode_ignores_normal_messages_and_long_line_continuations(self):
        log = ("Unity.TestRunner:ExecuteEnumerableAndRecordExceptions ()\n"
               "Checking NullReferenceException: expected case\n" + self.stack
               + "x" * 65536 + "Exception: still part of a payload\n")
        self.assertEqual(self.invoke(log, strict=True), (0, ""))

    def test_missing_empty_or_whitespace_logs_are_diagnostic_by_default(self):
        for log in (None, "", "\n   \n"):
            with self.subTest(log=log):
                status, errors = self.invoke(log)
                self.assertEqual(status, 0)
                self.assertIn("WARNING: Editor.log", errors)
                self.assertEqual(self.invoke(log, strict=True)[0], 2)

    def test_strict_check_preserves_xml_failures_and_editor_errors(self):
        self.assertEqual(self.invoke(None, strict=True, result="Failed")[0], 1)
        status, errors = self.invoke(self.conversion, strict=True, exit_code=3)
        self.assertEqual(status, 2)
        self.assertIn("Unity exited 3", errors)


class ParrelSyncProjects(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name).resolve() / "Game [demo]"
        (self.source / "Assets").mkdir(parents=True)
        (self.source / "ProjectSettings").mkdir()
        (self.source / "ProjectSettings/ProjectVersion.txt").touch()

    def reserve(self, project, pool=None, wait=0):
        return runner.test_project(project, SimpleNamespace(parrelsync=pool, clone_wait=wait, timeout=5))

    def clone(self, number):
        clone = self.source.with_name(self.source.name + "_clone_" + str(number))
        clone.mkdir()
        (clone / ".clone").touch()
        # Windows directory junctions do not require symlink privileges.
        for name in ("Assets", "ProjectSettings"):
            if os.name == "nt":
                from _winapi import CreateJunction
                CreateJunction(str(self.source / name), str(clone / name))
            else:
                (clone / name).symlink_to(self.source / name, target_is_directory=True)
        return clone

    def test_discovery_requires_clone_marker_number_and_shared_source_assets(self):
        valid = self.clone(0)
        (self.clone(1) / ".clone").unlink()
        self.clone("backup")
        foreign = self.source.with_name(self.source.name + "_clone_2")
        (foreign / "Assets").mkdir(parents=True)
        (foreign / "ProjectSettings").mkdir()
        (foreign / "ProjectSettings/ProjectVersion.txt").touch()
        (foreign / ".clone").touch()
        self.assertEqual(runner.parrelsync_clones(self.source), [valid])
        (valid / ".clone").unlink()
        with self.assertRaisesRegex(ValueError, "No usable"), self.reserve(self.source):
            self.fail("Do not create more copies when an unfinished clone needs inspection")
        with self.assertRaisesRegex(ValueError, "linked"), self.reserve(foreign):
            self.fail("A marker alone is not a ParrelSync clone")

    def test_explicit_and_pool_runs_exclude_each_other_and_release_on_failure(self):
        first, second = self.clone(0), self.clone(1)
        with self.reserve(first):
            with self.assertRaisesRegex(RuntimeError, "test failure"):
                with self.reserve(self.source) as chosen:
                    self.assertEqual(chosen, second)
                    with self.assertRaisesRegex(ValueError, "busy"), self.reserve(second):
                        self.fail("An active reservation was reused")
                    raise RuntimeError("test failure")
            with self.reserve(self.source) as chosen:
                self.assertEqual(chosen, second)

    def test_wait_for_editor_to_exit(self):
        clone = self.clone(0)
        (clone / "Temp").mkdir()
        lock = clone / "Temp/UnityLockfile"
        lock.touch()
        with patch.object(runner, "editor_is_open", side_effect=[True, False, False]), patch.object(runner.time, "sleep") as sleep:
            with self.reserve(clone, wait=10) as chosen:
                self.assertEqual(chosen, clone)
            sleep.assert_called_once()

    def test_unlocked_editor_file_remains_reusable(self):
        clone = self.clone(0)
        (clone / "Temp").mkdir()
        lockfile = clone / "Temp/UnityLockfile"
        lockfile.touch()
        with self.reserve(clone) as chosen:
            self.assertEqual(chosen, clone)
            self.assertTrue(lockfile.exists())

    def test_dependency_checks_apply_to_pool_and_pinned_clones(self):
        stale, current = self.clone(0), self.clone(1)
        names = ("manifest.json", "packages-lock.json")
        for project in (self.source, stale, current):
            folder = project / "Packages"
            folder.mkdir()
            for name in names:
                values = {"team.a": "1", "team.b": "old" if project == stale else "2"}
                (folder / name).write_text(json.dumps({"dependencies": values}, indent=4 if project == current else None))
        with self.reserve(self.source) as chosen:
            self.assertEqual(chosen, current)
        with self.assertRaisesRegex(ValueError, "manifest.json: team.b; packages-lock.json: team.b"):
            with self.reserve(stale):
                self.fail("Stale clone was accepted")
        (current / "Packages/manifest.json").unlink()
        with patch.object(runner, "create_clone") as create:
            with self.assertRaisesRegex(ValueError, "manifest.json missing"):
                with self.reserve(self.source):
                    self.fail("No clone has the source dependencies")
            create.assert_not_called()

    def test_same_package_version_cannot_hide_an_old_bootstrap_script(self):
        stale, current = self.clone(0), self.clone(1)
        for project, script in ((self.source, "new"), (stale, "old"), (current, "new")):
            package = project / runner.BOOTSTRAP_PACKAGE
            package.mkdir(parents=True)
            (package / "package.json").write_text('{"version":"1.0.0"}')
            (package / "Startup.cs").write_text(script)
        with self.reserve(self.source) as chosen:
            self.assertEqual(chosen, current)
        with self.assertRaisesRegex(ValueError, "mcp-startup: Startup.cs"), self.reserve(stale):
            self.fail("An old bootstrap script was accepted")

    def test_open_editor_can_create_clone_with_the_cached_cli(self):
        tools = self.source / ".unity-tools"
        tools.mkdir()
        (tools / "mcp-uv-path.txt").write_text("private-runtime", encoding="utf-8")
        with patch.object(runner, "editor_is_open", return_value=True), \
                patch.object(runner.shutil, "which", side_effect=[None, "private-runtime/uvx"]) as which, \
                patch.object(runner.subprocess, "run", return_value=SimpleNamespace(
                    returncode=0, stdout='{"result":{"success":true}}', stderr="")) as run:
            runner.create_clone(self.source, SimpleNamespace(timeout=10), [])
        self.assertEqual(which.call_args.args, ("uvx",))
        self.assertEqual(which.call_args.kwargs, {"path": "private-runtime"})
        command = run.call_args.args[0]
        self.assertEqual(command[:7], ["private-runtime/uvx", "--offline", "--python", "3.12", "--from",
                                      "mcpforunityserver==10.3.0", "unity-mcp"])
        self.assertIn("CreateCloneFromCurrent", command[-1])

    def invoke(self, project, platform, *flags):
        argv = ["unity-test", "--project", str(project), "--platform", platform, "--editor", "Unity", *flags]
        with patch("sys.argv", argv), patch.object(runner, "check_editor", return_value="2021"), \
                patch.object(runner, "run_tests", return_value=0) as launch:
            with redirect_stderr(io.StringIO()) as errors:
                result = runner.main()
        return result, (launch.call_args.args[1] if launch.called else None), errors.getvalue()

    def test_cli_routes_only_to_verified_clones(self):
        clone = self.clone(0)
        for platform in ("PlayMode", "EditMode"):
            for path, flags, expected in ((self.source, [], clone), (clone, [], clone),
                                          (self.source, ["--parrelsync"], clone),
                                          (clone, ["--direct"], clone)):
                with self.subTest(platform=platform, flags=flags, path=path):
                    self.assertEqual(self.invoke(path, platform, *flags), (0, expected, ""))

    def test_cli_creates_first_clone_and_reuses_it(self):
        with patch.object(runner, "create_clone", side_effect=lambda source, args, existing: self.clone(0)) as create:
            for _ in range(2):
                status, project, error = self.invoke(self.source, "PlayMode")
                self.assertEqual((status, project.name, error), (0, self.source.name + "_clone_0", ""))
            create.assert_called_once()

    def test_creation_waits_for_plugin_links_to_become_visible(self):
        first = self.clone(0)
        with self.reserve(first), patch.object(runner, "create_clone") as create, \
                patch.object(runner.time, "sleep", side_effect=lambda _: self.clone(1)) as sleep:
            status, project, error = self.invoke(self.source, "PlayMode")
        self.assertEqual((status, project.name, error), (0, self.source.name + "_clone_1", ""))
        create.assert_called_once()
        sleep.assert_called_once()

    def test_simultaneous_allocations_get_distinct_clones_then_reuse(self):
        start, claimed = Barrier(3), Barrier(3)
        def run(_):
            start.wait(timeout=10)
            with self.reserve(self.source) as clone:
                claimed.wait(timeout=10)
                return clone
        with patch.object(runner, "create_clone", side_effect=lambda s, a, old: self.clone(len(old))) as create:
            with ThreadPoolExecutor(max_workers=3) as pool:
                clones = set(pool.map(run, range(3)))
            self.assertEqual(len(clones), 3)
            with self.reserve(self.source) as reused:
                self.assertIn(reused, clones)
            self.assertEqual(create.call_count, 3)

    def test_original_project_expands_when_editor_owns_the_only_clone(self):
        busy = self.clone(0)
        (busy / "Temp").mkdir()
        (busy / "Temp/UnityLockfile").touch()
        with patch.object(runner, "editor_is_open", side_effect=lambda path: path == busy / "Temp/UnityLockfile"), \
                patch.object(runner, "create_clone", side_effect=lambda s, a, old: self.clone(1)) as create:
            with self.reserve(self.source, wait=60) as chosen:
                self.assertNotEqual(chosen, busy)
            create.assert_called_once()

    def test_cli_never_launches_main_on_direct_creation_failure_or_busy_pinned_clone(self):
        status, project, error = self.invoke(self.source, "PlayMode", "--direct")
        self.assertEqual((status, project), (2, None))
        self.assertIn("main Editor", error)
        with patch.object(runner, "create_clone", side_effect=ValueError("ParrelSync missing")):
            status, project, error = self.invoke(self.source, "PlayMode")
        self.assertEqual((status, project), (2, None))
        self.assertIn("ParrelSync missing", error)
        clone = self.clone(0)
        with self.reserve(clone), patch.object(runner, "create_clone") as create:
            status, project, error = self.invoke(clone, "PlayMode")
            create.assert_not_called()
        self.assertEqual((status, project), (2, None))
        self.assertIn("busy", error)


if __name__ == "__main__":
    unittest.main()
