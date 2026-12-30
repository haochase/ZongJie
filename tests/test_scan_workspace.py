import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "scan_workspace.py"


def init_git_workspace(path):
    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "Alice Dev",
        "GIT_AUTHOR_EMAIL": "alice@example.com",
        "GIT_COMMITTER_NAME": "Alice Dev",
        "GIT_COMMITTER_EMAIL": "alice@example.com",
    })
    subprocess.run(["git", "init", "-q"], cwd=path, env=env, check=True)
    subprocess.run(["git", "config", "user.name", "Alice Dev"], cwd=path, env=env, check=True)
    subprocess.run(["git", "config", "user.email", "alice@example.com"], cwd=path, env=env, check=True)

    files = {
        "src/payment/retry.py": "def retry(): pass\n",
        "docs/payment-prd-change.md": "# 支付重试需求变更\n新增幂等键校验，联系人 alice@example.com。\n",
        "chat-logs/agent-session.jsonl": (
            json.dumps({"role": "user", "content": "帮我重构支付重试队列，token=secret123"}, ensure_ascii=False) + "\n"
            + json.dumps({"role": "assistant", "content": "已完成支付重试拆分并补充单元测试"}, ensure_ascii=False) + "\n"
        ),
        "logs/test-report.log": "Ran 18 tests in 1.2s\nOK\nPhone 13800138000\n",
        "docs/assets/payment-flow.png": "PNG-PLACEHOLDER",
        ".claude/skills/zongjie/SKILL.md": "runtime file should be excluded\n",
        ".env": "API_KEY=should_not_appear\n",
    }
    for rel, content in files.items():
        target = Path(path) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    subprocess.run(["git", "add", "."], cwd=path, env=env, check=True)
    subprocess.run(["git", "commit", "-qm", "feat(payment): add idempotent retry queue"], cwd=path, env=env, check=True)

    # Second commit by another teammate in a different module
    env_b = env.copy()
    env_b.update({
        "GIT_AUTHOR_NAME": "Bob Ops",
        "GIT_AUTHOR_EMAIL": "bob@example.com",
        "GIT_COMMITTER_NAME": "Bob Ops",
        "GIT_COMMITTER_EMAIL": "bob@example.com",
    })
    (Path(path) / "src" / "billing").mkdir(parents=True, exist_ok=True)
    (Path(path) / "src" / "billing" / "invoice.py").write_text("def invoice(): pass\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=path, env=env_b, check=True)
    subprocess.run(["git", "commit", "-qm", "feat(billing): export monthly invoice"], cwd=path, env=env_b, check=True)


class ScanWorkspaceTests(unittest.TestCase):
    def test_git_workspace_groups_modules_and_redacts_all_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            init_git_workspace(directory)
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPT),
                    "--workspace", directory,
                    "--author", "alice@example.com",
                    "--author", "bob@example.com",
                    "--budget", "annual",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["scan_meta"]["source_mode"], "workspace_git")
            self.assertEqual(data["scan_meta"]["privacy_mode"], "strict")
            self.assertEqual(data["scan_meta"]["workspace"], "<workspace>")
            self.assertGreaterEqual(data["observed_stats"]["modules_grouped"], 2)
            self.assertEqual(data["observed_stats"]["commits_scanned"], 2)
            self.assertGreaterEqual(data["observed_stats"]["chats_scanned"], 1)
            self.assertGreaterEqual(data["observed_stats"]["logs_scanned"], 1)
            self.assertGreaterEqual(data["observed_stats"]["assets_scanned"], 1)
            self.assertGreater(data["scan_meta"]["excluded_runtime_count"], 0)
            self.assertGreater(data["scan_meta"]["excluded_sensitive_count"], 0)

            # Strict content redaction across docs, chats, and logs
            raw_json = result.stdout
            self.assertNotIn("alice@example.com", raw_json)
            self.assertNotIn("secret123", raw_json)
            self.assertNotIn("13800138000", raw_json)
            self.assertNotIn("should_not_appear", raw_json)
            self.assertIn("Ran 18 tests", data["log_sources"][0]["summary"])
            self.assertEqual(data["asset_sources"][0]["source_id"], "asset:docs/assets/payment-flow.png")

    def test_non_git_workspace_falls_back_gracefully(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "logs").mkdir()
            (root / "screenshots").mkdir()
            (root / "docs" / "req-v2.md").write_text("# 需求变更 V2\n补充审批流。\n", encoding="utf-8")
            (root / "logs" / "pytest.log").write_text("12 passed in 0.4s\n", encoding="utf-8")
            (root / "screenshots" / "demo.png").write_text("IMG", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--workspace", str(root)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["scan_meta"]["source_mode"], "workspace_documents")
            self.assertFalse(data["scan_meta"]["has_git"])
            self.assertEqual(data["observed_stats"]["documents_scanned"], 1)
            self.assertEqual(data["observed_stats"]["logs_scanned"], 1)
            self.assertEqual(data["observed_stats"]["assets_scanned"], 1)
            self.assertGreaterEqual(data["observed_stats"]["modules_grouped"], 1)

    def test_out_file_must_stay_outside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "note.md").write_text("# Note\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--workspace", str(root), "--out-file", str(root / "out.json")],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("outside --workspace", result.stdout)


if __name__ == "__main__":
    unittest.main()
