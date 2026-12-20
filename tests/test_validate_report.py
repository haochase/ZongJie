import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "validate_report.py"


class ValidateReportTests(unittest.TestCase):
    def write_fixture(self, directory):
        evidence = {
            "scan_meta": {"repo": "C:/work/project"},
            "candidate_events": [{"source_id": "event:abc123", "commit": "abc123"}],
            "document_sources": [{"source_id": "doc:README.md", "path": "README.md"}],
        }
        evidence_path = Path(directory) / "evidence.json"
        evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
        return evidence_path

    def run_validator(self, report, evidence, strict=False):
        report_path = evidence.parent / "report.md"
        report_path.write_text(report, encoding="utf-8")
        args = [sys.executable, str(SCRIPT), "--report", str(report_path), "--evidence", str(evidence)]
        if strict:
            args.append("--strict")
        result = subprocess.run(args, text=True, encoding="utf-8", capture_output=True)
        return result.returncode, json.loads(result.stdout)

    def test_valid_references_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = self.write_fixture(Path(directory))
            code, result = self.run_validator(
                "完成修复，涉及认证路径 [[event:abc123]]。\nREADME 记录了范围 [[doc:README.md]]。",
                evidence,
            )
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["metrics"]["references_resolved"], 2)

    def test_unknown_reference_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = self.write_fixture(Path(directory))
            code, result = self.run_validator("完成修复 [[event:missing]]。", evidence)
            self.assertEqual(code, 1)
            self.assertEqual(result["errors"][0]["type"], "unknown_reference")

    def test_strict_mode_rejects_citationless_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = self.write_fixture(Path(directory))
            code, result = self.run_validator("延迟降低 25%。", evidence, strict=True)
            self.assertEqual(code, 1)
            self.assertEqual(result["warnings"][0]["type"], "citationless_claim_line")


if __name__ == "__main__":
    unittest.main()
