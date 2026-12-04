"""Integration checks for the perf.py command; fixtures contain synthetic timings."""

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "性能基准/perf.py"


def capture(run_id):
    return {"schema": 1, "run_id": run_id, "revision": "1.0", "scene": "Assets/Test.unity",
            "scenario": "测试", "workload": "test/v1", "workload_config": "seed=42;n=100",
            "warmup": 10, "sample_count": 20,
            "environment": {"platform": "Android", "device": "test phone", "os": "test-os",
                            "gpu": "test-gpu", "graphics_api": "test-api", "unity": "2021.3",
                            "build": "development", "quality": "medium", "resolution": "800x600",
                            "vsync": "0", "target_fps": "60", "time_scale": "1"},
            "metrics": [{"name": "work_ms", "unit": "ms", "samples": [2] * 20},
                        {"name": "frame_ms", "unit": "ms", "samples": [16] * 20}]}


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.baseline = capture("first")
        self.candidate = capture("second")

    def compare(self, *options):
        paths = [self.root / "基线.json", self.root / "候选.json"]
        inputs = [json.dumps(doc, ensure_ascii=False).encode("utf-8")
                  for doc in (self.baseline, self.candidate)]
        for path, content in zip(paths, inputs):
            path.write_bytes(content)
        cmd = [sys.executable, "-B", str(CLI), "compare", "--baseline", str(paths[0]),
               "--candidate", str(paths[1]), *options]
        run = subprocess.run(cmd, capture_output=True, timeout=30)
        for path, content in zip(paths, inputs):
            self.assertEqual(path.read_bytes(), content)
        return run.returncode, (run.stdout + run.stderr).decode("utf-8")

    def test_identical_timings_and_different_revision(self):
        self.candidate["revision"] = "2.0"
        self.candidate["metrics"].reverse()
        code, output = self.compare()
        self.assertEqual(code, 0, output)
        self.assertIn("2.0000/2.0000", output)
        self.assertEqual(output.count("PASS"), 2)

    def test_median_and_tail_can_each_reveal_regression(self):
        samples = self.candidate["metrics"][0]["samples"]
        samples[:] = [3] * 20
        self.assertEqual(self.compare()[0], 1)
        samples[:] = [2.2] * 20
        self.assertEqual(self.compare()[0], 0)
        samples[:] = [2] * 18 + [2.4] * 2
        code, out = self.compare()
        self.assertEqual(code, 1, out)
        self.assertIn("2.0000/2.4000", out)
        self.assertIn("+0.00%/+20.00%", out)
        self.assertEqual(self.compare("--max-regression-pct", "22")[0], 0)

    def test_noise_in_either_run(self):
        for target in (self.baseline, self.candidate):
            samples = target["metrics"][0]["samples"]
            samples[0] = 9
            code, out = self.compare()
            self.assertEqual(code, 2, out)
            self.assertIn("NOISE", out)
            samples[0] = 2

    def test_conditions_must_match(self):
        for field in ("scene", "scenario", "workload", "workload_config", "warmup",
                      *self.candidate["environment"]):
            record = self.candidate if field in self.candidate else self.candidate["environment"]
            original = record[field]
            record[field] = 1 if field == "warmup" else "changed"
            with self.subTest(field=field):
                code, out = self.compare()
                self.assertEqual(code, 2)
                self.assertIn("incomparable", out)
            record[field] = original
        self.candidate["run_id"] = self.baseline["run_id"]
        self.assertIn("same run_id", self.compare()[1])

    def test_missing_or_invalid_samples_and_metadata(self):
        for value in (0, -1, math.nan, math.inf, True, "2"):
            self.candidate["metrics"][0]["samples"][2] = value
            self.assertEqual(self.compare()[0], 2)
        self.candidate = capture("second")
        self.candidate["metrics"][1]["samples"].pop()
        self.assertEqual(self.compare()[0], 2)
        for field, value in (("schema", True), ("sample_count", 1), ("warmup", 0),
                             ("scene", ""), ("metrics", []), ("environment", {})):
            self.candidate = capture("second")
            self.candidate[field] = value
            self.assertEqual(self.compare()[0], 2)

    def test_metric_mismatch_and_thresholds(self):
        for field, value in (("unit", "fps"), ("name", "other"), ("name", "frame_ms")):
            self.candidate = capture("second")
            self.candidate["metrics"][0][field] = value
            self.assertEqual(self.compare()[0], 2)
        self.candidate = capture("second")
        for flag, val in (("--max-regression-pct", "-1"), ("--max-regression-pct", "nan"),
                          ("--max-noise-pct", "inf"), ("--max-noise-pct", "0")):
            self.assertEqual(self.compare(flag, val)[0], 2)


if __name__ == "__main__":
    unittest.main()
