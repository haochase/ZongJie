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

    def test_strict_privacy_redacts_sensitive_document_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.md").write_text(
                "Contact alice@example.com. token=abc123. Phone 13800138000.\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--privacy", "strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            excerpt = data["document_sources"][0]["excerpt"]
            self.assertNotIn("alice@example.com", excerpt)
            self.assertNotIn("abc123", excerpt)
            self.assertNotIn("13800138000", excerpt)
            self.assertIn("<redacted-email>", excerpt)
            self.assertIn("<redacted-secret>", excerpt)
            self.assertIn("<redacted-phone>", excerpt)

    def test_file_inputs_with_duplicate_names_get_unique_source_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "one"
            second = Path(directory) / "two"
            first.mkdir()
            second.mkdir()
            first_file = first / "notes.md"
            second_file = second / "notes.md"
            first_file.write_text("first", encoding="utf-8")
            second_file.write_text("second", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--file", str(first_file), "--file", str(second_file)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(
                {item["source_id"] for item in data["document_sources"]},
                {"doc:selected-1/notes.md", "doc:selected-2/notes.md"},
            )

    def test_default_privacy_mode_is_strict_and_standard_can_be_opted_in(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.md").write_text("Contact alice@example.com.\n", encoding="utf-8")
            default_res = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(default_res.returncode, 0, default_res.stderr)
            default_data = json.loads(default_res.stdout)
            self.assertEqual(default_data["scan_meta"]["privacy_mode"], "strict")
            self.assertEqual(default_data["scan_meta"]["root"], "<root>")
            self.assertIn("<redacted-email>", default_data["document_sources"][0]["excerpt"])

            std_res = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--privacy", "standard"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(std_res.returncode, 0, std_res.stderr)
            std_data = json.loads(std_res.stdout)
            self.assertEqual(std_data["scan_meta"]["privacy_mode"], "standard")
            self.assertEqual(std_data["scan_meta"]["root"], str(root.resolve()))
            self.assertIn("alice@example.com", std_data["document_sources"][0]["excerpt"])

    def test_agent_runtime_paths_are_excluded_from_document_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "work.md").write_text("# Weekly work\nShipped queue fix.\n", encoding="utf-8")
            runtime_a = root / ".claude" / "skills" / "zongjie"
            runtime_b = root / ".agents" / "skills" / "demo"
            runtime_a.mkdir(parents=True)
            runtime_b.mkdir(parents=True)
            (runtime_a / "SKILL.md").write_text("# Runtime instruction\n", encoding="utf-8")
            (runtime_b / "notes.md").write_text("# Runtime notes\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--pattern", "**/*.md"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual([item["source_id"] for item in data["document_sources"]], ["doc:work.md"])
            self.assertEqual(data["scan_meta"]["excluded_runtime_count"], 2)
            self.assertIn("agent runtime paths were skipped", data["scan_meta"]["warnings"])


if __name__ == "__main__":
    unittest.main()
