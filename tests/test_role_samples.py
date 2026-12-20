import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_ROOT = ROOT / "examples" / "role-samples"
VALIDATOR = ROOT / "skills" / "zongjie" / "scripts" / "validate_report.py"
ROLES = ("engineering", "product", "design", "research", "operations")


class RoleSampleTests(unittest.TestCase):
    def test_all_role_samples_have_cited_outputs(self):
        for role in ROLES:
            role_dir = SAMPLE_ROOT / role
            evidence = role_dir / "evidence.json"
            report = role_dir / "output.md"
            self.assertTrue((role_dir / "input.md").is_file(), role)
            self.assertTrue(evidence.is_file(), role)
            self.assertTrue(report.is_file(), role)
            data = json.loads(evidence.read_text(encoding="utf-8"))
            self.assertEqual(data["document_sources"][0]["source_id"], "doc:input.md")
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), "--report", str(report), "--evidence", str(evidence), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
