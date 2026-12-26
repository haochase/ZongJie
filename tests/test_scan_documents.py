import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "scan_documents.py"


class ScanDocumentsTests(unittest.TestCase):
    def test_selected_materials_get_source_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.md").write_text("# 方案记录\n完成了用户访谈整理。\n", encoding="utf-8")
            (root / "meeting.txt").write_text("下一步确认灰度范围。\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--pattern", "**/*", "--budget", "detailed"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["observed_stats"]["documents_scanned"], 2)
            self.assertEqual({item["source_id"] for item in data["document_sources"]}, {"doc:notes.md", "doc:meeting.txt"})

    def test_out_file_must_stay_outside_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.md").write_text("notes", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--out-file", str(root / "preview.json")],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("outside --root", result.stdout)

    def test_strict_privacy_redacts_root_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.md").write_text("# Notes\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--privacy", "strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["scan_meta"]["privacy_mode"], "strict")
            self.assertEqual(data["scan_meta"]["root"], "<root>")


if __name__ == "__main__":
    unittest.main()
