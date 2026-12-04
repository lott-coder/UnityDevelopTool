import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CONVERTER = Path(__file__).resolve().parents[1]/"ExcelToUnity/convert_table.py"


class Tables(unittest.TestCase):
    def test_key_list_and_resource_formats(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/"配置.tsv"
            dest = Path(temp)/"配置.json"
            for mode in ["KT", "IT", "AT"]:
                key = "" if mode == "IT" else "001"
                source.write_text(f"Rewards\t奖励\t{mode}\n中文说明\nid\tasset\t备注\n{key}\titem/001\t测试\n",
                                  encoding="utf-8-sig")
                run = subprocess.run([sys.executable, str(CONVERTER), "--input", str(source), "--out", str(dest)],
                                     capture_output=True)
                self.assertEqual(run.returncode, 0, run.stderr)
                data = json.loads(dest.read_text(encoding="utf-8"))
                row = data["rows"][0]
                self.assertEqual(row["key"], key)
                if mode == "AT":
                    self.assertEqual(row["note"], "测试")
                    self.assertEqual(row["values"], ["item/001"])
                if mode == "IT":
                    self.assertEqual(row["values"][0], "")

    def test_opt_in_legacy_kt_filters_and_trims_retained_values(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/"old.tsv"
            dest = Path(temp)/"result.json"
            source.write_text("Rewards\t说明\tKT\n说明\nid\titem\tcomment\n001\t\tnote\n002\t coin \t\n",
                              encoding="utf8")
            args = [sys.executable, str(CONVERTER), "--input", str(source), "--out", str(dest), "--exclude", "comment"]
            for flags, expected in (([], [("001", ""), ("002", " coin ")]), (["--legacy-kt"], [("002", "coin")])):
                subprocess.run(args + flags, capture_output=True, check=True)
                rows = json.loads(dest.read_bytes())["rows"]
                self.assertEqual([(row["key"], row["values"][0]) for row in rows], expected)

    def test_invalid_replacement_keeps_old_table(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/"source.tsv"
            dest = Path(temp)/"protected.json"
            dest.write_bytes(b"original")
            source.write_text("T\t\tKT\ninfo\nid\tflag\n0001\tY\n0001\tN", encoding="utf-8")
            result = subprocess.run([sys.executable,str(CONVERTER),"--input",str(source),"--out",str(dest)],
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(dest.read_bytes(), b"original")
