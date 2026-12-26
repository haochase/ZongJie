import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "demo.py"


class DemoTests(unittest.TestCase):
    def run_demo(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_demo_stops_at_evidence_review_before_confirmation(self):
        result = self.run_demo()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("EVIDENCE_REVIEW_REQUIRED", result.stdout)
        self.assertIn("待确认", result.stdout)
        self.assertNotIn("# 本周工作总结", result.stdout)

    def test_confirmed_demo_shows_compact_report(self):
        result = self.run_demo("--confirmed")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("# 本周工作总结", result.stdout)
        self.assertIn("完成了导出接口队列重构", result.stdout)
        self.assertIn("压测环境、样本量和前后对比结果", result.stdout)


if __name__ == "__main__":
    unittest.main()
