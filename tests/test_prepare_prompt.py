import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "prepare_prompt.py"


class PreparePromptTests(unittest.TestCase):
    def make_repo(self, directory):
        repo = Path(directory)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "Demo Author"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.email", "demo@example.com"], cwd=repo, check=True)
        (repo / "README.md").write_text(
            "# Weekly notes\nContact alice@example.com. token=secret-value.\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "."], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "feat: add weekly notes"], cwd=repo, check=True)
        return repo

    def run_prepare(self, repo, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(repo), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_weekly_prompt_contains_evidence_gate_and_redacted_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.make_repo(directory)
            result = self.run_prepare(repo, "--mode", "weekly")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("EVIDENCE_REVIEW_REQUIRED", result.stdout)
            self.assertIn("weekly", result.stdout)
            self.assertIn("event:", result.stdout)
            self.assertIn("Demo Author <redacted>", result.stdout)
            self.assertNotIn("alice@example.com", result.stdout)
            self.assertNotIn("secret-value", result.stdout)
            self.assertNotIn(str(repo), result.stdout)

    def test_prompt_file_must_stay_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.make_repo(directory)
            result = self.run_prepare(repo, "--out-file", str(repo / "prompt.md"))
            self.assertEqual(result.returncode, 2)
            self.assertIn("outside the selected source", result.stdout)

    def test_document_root_can_prepare_a_cross_host_prompt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "notes"
            root.mkdir()
            (root / "weekly.md").write_text(
                "# 本周记录\nContact alice@example.com. token=secret-value.\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--pattern", "**/*.md"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("source: Markdown/TXT 文档", result.stdout)
            self.assertIn("files returned: 1", result.stdout)
            self.assertIn("doc:weekly.md", result.stdout)
            self.assertNotIn("alice@example.com", result.stdout)
            self.assertNotIn("secret-value", result.stdout)

    def test_share_mode_requires_an_existing_public_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.make_repo(directory)
            result = self.run_prepare(repo, "--mode", "share")
            self.assertEqual(result.returncode, 2)
            self.assertIn("shareable_public checkpoint", result.stdout)

    def test_workspace_annual_report_packet_includes_modules_and_style(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.make_repo(directory)
            (repo / "logs").mkdir()
            (repo / "logs" / "test.log").write_text("Ran 10 tests\nOK\n", encoding="utf-8")
            (repo / "screenshots").mkdir()
            (repo / "screenshots" / "overview.png").write_text("PNG", encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPT),
                    "--workspace", str(repo),
                    "--mode", "annual-report",
                    "--style", "管理述职风",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("EVIDENCE_REVIEW_REQUIRED", result.stdout)
            self.assertIn("模式：`annual-report`", result.stdout)
            self.assertIn("指定文风：管理述职风", result.stdout)
            self.assertIn("分模块候选工作摘要", result.stdout)
            self.assertIn("log:logs/test.log", result.stdout)
            self.assertIn("asset:screenshots/overview.png", result.stdout)


if __name__ == "__main__":
    unittest.main()
