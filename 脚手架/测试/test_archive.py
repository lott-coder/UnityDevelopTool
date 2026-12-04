"""Run with python -B -m unittest discover -s tests -p test_archive.py."""

import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[2] / "AI工具链/归档/task.py"


def example(**changes):
    record = {
        "id": "2026-12-01-红点", "title": "验证商店红点", "mode": "direct", "status": "done",
        "summary": "检查了叶节点与父节点。", "files": ["Assets/商店.cs"], "follow_up": [],
        "verification": [{"check": "检查回收复用", "result": "passed", "detail": "已观察到预期现象。"}]
    }
    return dict(record, **changes)


def encoded(record):
    return json.dumps(record, ensure_ascii=False).encode("utf-8")


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive_dir = self.root / "change" / "_misc" / example()["id"] / "tasks"
        self.destination = self.archive_dir / (example()["id"] + ".md")

    def run_cli(self, raw, input_name="-", project=None):
        args = [sys.executable, "-B", str(CLI), "archive", "--input", input_name]
        if project is not None:
            args.extend(["--project", str(project)])
        return subprocess.run(args, input=raw, capture_output=True, cwd=str(self.root), timeout=30)

    def test_stdin_and_file_retries_preserve_original(self):
        sample = example()
        first = self.run_cli(encoded(sample))
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout.decode("utf-8").strip(), str(self.destination))
        content = self.destination.read_bytes()
        markdown = content.decode("utf-8")
        for key in ("id", "title", "summary", "status", "mode"):
            self.assertIn(sample[key], markdown)
        self.assertIn("[passed] 检查回收复用", markdown)
        self.assertIn("Assets/商店.cs", markdown)
        initial_mtime = self.destination.stat().st_mtime_ns
        input_file = self.root / "归档输入.json"
        input_file.write_text(json.dumps(sample, sort_keys=True, indent=2), encoding="utf-8-sig")
        retry = self.run_cli(b"", str(input_file), self.root)
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertEqual(self.destination.stat().st_mtime_ns, initial_mtime)
        conflict = self.run_cli(encoded(example(summary="另一项工作")))
        self.assertNotEqual(conflict.returncode, 0)
        self.assertIn(b"different content", conflict.stderr)
        self.assertEqual(self.destination.read_bytes(), content)
        self.assertEqual(list(self.archive_dir.iterdir()), [self.destination])

    def test_non_success_and_non_applicable(self):
        for status, result in (("partial", "failed"), ("blocked", "not-run"),
                               ("cancelled", "not-run"), ("done", "not-applicable")):
            with self.subTest(status=status):
                sample = example(id=status, mode="workflow", status=status, files=[],
                                 follow_up=["请核实输入"],
                                 verification=[{"check": "真机", "result": result, "detail": "已记录原因"}])
                run = self.run_cli(encoded(sample), project=self.root)
                self.assertEqual(run.returncode, 0, run.stderr)
                report = (self.root / "change" / "_misc" / status / "tasks" / (status + ".md")).read_text(encoding="utf-8")
                self.assertIn(result, report)
                self.assertIn("请核实输入", report)

    def test_invalid_input_has_no_side_effects(self):
        samples = [b"\xff", b"{", b"[]", b"null", b'{"id":"a","id":"b"}', encoded({}),
                   encoded(example(title=" \t")), encoded(example(summary="")),
                   encoded(example(verification=[])), encoded(example(status="success")),
                   encoded(example(mode=["workflow"])), encoded(example(files="file")),
                   encoded(example(added=True)), encoded(example(follow_up=[""])),
                   encoded(example(verification=[{"check": "unit", "result": "passed", "detail": ""}]))]
        for result in ("failed", "not-run", "untested"):
            samples.append(encoded(example(verification=[{"check": "run", "result": result, "detail": "reason"}])))
        for raw in samples:
            with self.subTest(raw=raw):
                run = self.run_cli(raw)
                self.assertNotEqual(run.returncode, 0)
                self.assertNotIn(b"Traceback", run.stderr)
        self.assertFalse((self.root / "change").exists())

    def test_invalid_ids_and_project(self):
        for task_id in ("..", "../outside", r"..\outside", "/outside", "x:stream", "name.",
                        "Nul", "com1", "LPT²", "a b", "-oops", "a" * 101):
            with self.subTest(task_id=task_id):
                self.assertNotEqual(self.run_cli(encoded(example(id=task_id))).returncode, 0)
        missing = self.root / "missing"
        self.assertNotEqual(self.run_cli(encoded(example()), project=missing).returncode, 0)
        self.assertFalse(missing.exists())
        self.assertFalse((self.root / "change").exists())

    def test_static_symlinks_cannot_redirect_writes(self):
        outside = self.root / "other"
        outside.mkdir()
        docs = self.root / "change"
        try:
            docs.symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest("Directory symlinks unavailable: " + str(error))
        self.assertNotEqual(self.run_cli(encoded(example())).returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])
        docs.unlink()
        self.archive_dir.parent.mkdir(parents=True)
        self.archive_dir.symlink_to(outside, target_is_directory=True)
        self.assertNotEqual(self.run_cli(encoded(example())).returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])
        self.archive_dir.unlink()
        self.archive_dir.mkdir()
        other = outside / "record"
        other.write_bytes(b"keep")
        self.destination.symlink_to(other)
        self.assertNotEqual(self.run_cli(encoded(example())).returncode, 0)
        self.assertEqual(other.read_bytes(), b"keep")

    def test_concurrent_writers_publish_one_complete_version(self):
        variants = [example(summary=char * 16000) for char in ("甲", "乙")]
        inputs = [encoded(variants[index % 2]) for index in range(8)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(inputs)) as pool:
            runs = list(pool.map(self.run_cli, inputs))
        report = self.destination.read_text(encoding="utf-8")
        for sample in variants:
            won = sample["summary"] in report
            self.assertEqual(sum(record["summary"] in report for record in variants), 1)
            for i, run in enumerate(runs):
                if inputs[i] == encoded(sample):
                    self.assertEqual(run.returncode == 0, won, run.stderr)
        self.assertEqual(list(self.archive_dir.iterdir()), [self.destination])


if __name__ == "__main__":
    unittest.main()
