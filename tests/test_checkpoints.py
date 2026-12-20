import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAVE = ROOT / "skills" / "zongjie" / "scripts" / "save_checkpoint.py"
ROLLUP = ROOT / "skills" / "zongjie" / "scripts" / "rollup_checkpoints.py"


class CheckpointTests(unittest.TestCase):
    def write_inputs(self, directory):
        evidence = Path(directory) / "evidence.json"
        evidence.write_text(json.dumps({
            "scan_meta": {"repo": "sample://project"},
            "candidate_events": [],
            "document_sources": [{"source_id": "doc:notes.md", "path": "notes.md"}],
        }), encoding="utf-8")
        report = Path(directory) / "report.md"
        report.write_text("完成阶段整理 [[doc:notes.md]]。\n", encoding="utf-8")
        return report, evidence

    def test_save_requires_confirmation_and_writes_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            report, evidence = self.write_inputs(directory)
            checkpoint_dir = Path(directory) / "checkpoints"
            base = [sys.executable, str(SAVE), "--report", str(report), "--evidence", str(evidence), "--title", "阶段一", "--checkpoint-dir", str(checkpoint_dir)]
            rejected = subprocess.run(base, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(rejected.returncode, 0)
            accepted = subprocess.run(base + ["--confirmed"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            files = list(checkpoint_dir.glob("*.json"))
            self.assertEqual(len(files), 1)
            data = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertFalse(data["shareable_public"])

    def test_rollup_deduplicates_same_report(self):
        with tempfile.TemporaryDirectory() as directory:
            report, evidence = self.write_inputs(directory)
            checkpoint_dir = Path(directory) / "checkpoints"
            base = [sys.executable, str(SAVE), "--report", str(report), "--evidence", str(evidence), "--title", "阶段一", "--checkpoint-dir", str(checkpoint_dir), "--confirmed"]
            self.assertEqual(subprocess.run(base, capture_output=True, text=True, encoding="utf-8").returncode, 0)
            second = [sys.executable, str(SAVE), "--report", str(report), "--evidence", str(evidence), "--title", "阶段一副本", "--checkpoint-dir", str(checkpoint_dir), "--confirmed"]
            self.assertEqual(subprocess.run(second, capture_output=True, text=True, encoding="utf-8").returncode, 0)
            result = subprocess.run([sys.executable, str(ROLLUP), "--checkpoints-dir", str(checkpoint_dir)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout.count("完成阶段整理"), 1)


if __name__ == "__main__":
    unittest.main()
