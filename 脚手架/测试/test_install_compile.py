"""The default installer requires positive evidence from this run and target."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import subprocess


ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "AI工具链/Codex"), str(ROOT / "AI工具链/归档"), str(ROOT / "脚手架/验收")]
import install_compile


class InstallCompile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        (self.project / "ProjectSettings").mkdir()
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.53f1")
        self.directory = self.project / ".unity-tools/compile"

    def run_batch(self, changes=None, code=0, emit=True):
        def editor(args, **kwargs):
            self.assertIn("-forgetProjectPath", args)
            self.assertEqual(args[args.index("-projectPath") + 1], str(self.project))
            token = (self.directory / "request").read_text()
            receipt = dict(project=str(self.project), token=token, unity="2021.3.53f1", passed=True,
                           detail="plugins, com.unity.pipeline@0.7.0")
            receipt.update(changes or {})
            if emit:
                (self.directory / (token + ".json")).write_text(json.dumps(receipt))
            return subprocess.CompletedProcess(args, code)
        with patch.object(install_compile, "find_editor", return_value=Path("Unity")), patch.object(subprocess, "run", editor):
            install_compile.verify(self.project, None, 10, lambda root, rel: root / rel)

    def test_compile_requires_successful_process_and_fresh_positive_receipt(self):
        self.run_batch()
        for args in [dict(emit=False), dict(code=1), dict(changes={"passed": False}),
                     dict(changes={"token": "old"}), dict(changes={"project": str(self.project / "clone")}),
                     dict(changes={"unity": "wrong"}), dict(changes={"detail": "plugins"})]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.run_batch(**args)
            self.assertFalse((self.directory / "request").exists())

    def test_failed_batch_leaving_unlocked_file_can_run_again(self):
        (self.project / "Temp").mkdir()
        (self.project / "Temp/UnityLockfile").touch()
        self.run_batch()

    def test_busy_target_never_launches_another_editor_or_accepts_old_receipt(self):
        (self.project / "Temp").mkdir()
        (self.project / "Temp/UnityLockfile").touch()
        with patch.object(install_compile, "editor_is_open", return_value=True), \
                patch.object(install_compile, "wake_editor"), patch.object(install_compile, "find_editor") as launch:
            with self.assertRaisesRegex(ValueError, "Timed out"):
                install_compile.verify(self.project, None, 0, lambda root, rel: root / rel)
            launch.assert_not_called()
        self.assertFalse((self.directory / "request").exists())
