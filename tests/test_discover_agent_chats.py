import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DISCOVER = ROOT / "skills" / "zongjie" / "scripts" / "discover_agent_chats.py"
SCAN_WORKSPACE = ROOT / "skills" / "zongjie" / "scripts" / "scan_workspace.py"
CURATE = ROOT / "skills" / "zongjie" / "scripts" / "curate_summary.py"
VALIDATE = ROOT / "skills" / "zongjie" / "scripts" / "validate_report.py"


def slug_for(path):
    return re.sub(r"[^A-Za-z0-9]", "-", str(Path(path).resolve())).lower().strip("-")


def build_fake_agent_home(home_dir, project_a, project_b):
    home = Path(home_dir)

    # 1. Claude Code sessions: Project A (match) and Project B (must be ignored)
    cc_a = home / ".claude" / "projects" / slug_for(project_a)
    cc_b = home / ".claude" / "projects" / slug_for(project_b)
    cc_a.mkdir(parents=True)
    cc_b.mkdir(parents=True)
    (cc_a / "session-a.jsonl").write_text(
        "\n".join([
            json.dumps({
                "type": "user",
                "cwd": str(project_a),
                "message": {"role": "user", "content": "优化订单幂等重试逻辑，联系 alice@example.com，本地 /Users/alice/secret.txt"},
            }, ensure_ascii=False),
            json.dumps({
                "type": "assistant",
                "cwd": str(project_a),
                "message": {
                    "role": "assistant",
                    "content": [
                        {"type": "tool_result", "text": "RAW_TOOL_DUMP_MUST_NOT_APPEAR"},
                        {"type": "text", "text": "已完成订单幂等键校验和单测覆盖，token=xyz999"},
                    ],
                },
            }, ensure_ascii=False),
        ]) + "\n",
        encoding="utf-8",
    )
    (cc_b / "session-b.jsonl").write_text(
        json.dumps({
            "type": "user",
            "cwd": str(project_b),
            "message": {"role": "user", "content": "PROJECT_B_CONFIDENTIAL_TOPIC"},
        }, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 2. Codex CLI sessions: Project A (match) and Project B (must be ignored)
    codex_dir = home / ".codex" / "sessions" / "2026" / "12" / "30"
    codex_dir.mkdir(parents=True)
    (codex_dir / "codex-a.jsonl").write_text(
        "\n".join([
            json.dumps({"type": "session_meta", "payload": {"cwd": str(project_a)}}, ensure_ascii=False),
            json.dumps({
                "type": "event_msg",
                "payload": {"type": "user_message", "message": "排查导出任务超时，手机号 13900139000，目录 C:\\Users\\dev\\secret"},
            }, ensure_ascii=False),
            json.dumps({
                "type": "event_msg",
                "payload": {"type": "agent_message", "message": "已拆分异步导出队列并补齐超时重试"},
            }, ensure_ascii=False),
        ]) + "\n",
        encoding="utf-8",
    )
    (codex_dir / "codex-b.jsonl").write_text(
        "\n".join([
            json.dumps({"type": "session_meta", "payload": {"cwd": str(project_b)}}, ensure_ascii=False),
            json.dumps({"type": "event_msg", "payload": {"type": "user_message", "message": "OTHER_PROJECT_SECRET"}}, ensure_ascii=False),
        ]) + "\n",
        encoding="utf-8",
    )

    # 3. OpenCode sessions: Project A (match) and Project B (must be ignored)
    oc_dir = home / ".opencode" / "sessions"
    oc_dir.mkdir(parents=True)
    (oc_dir / "oc-a.json").write_text(
        json.dumps({
            "directory": str(project_a),
            "title": "梳理年度架构演进文档",
            "messages": [
                {"role": "user", "content": "整理架构决策记录与测试验收报告"},
                {"role": "assistant", "content": "已按模块归档架构文档与验收结论"},
            ],
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    (oc_dir / "oc-b.json").write_text(
        json.dumps({"directory": str(project_b), "title": "UNRELATED_OPENCODE_SESSION"}, ensure_ascii=False),
        encoding="utf-8",
    )


class DiscoverAgentChatsTests(unittest.TestCase):
    def test_list_only_discovers_only_matching_project_and_emits_no_body(self):
        with tempfile.TemporaryDirectory() as base:
            base_path = Path(base)
            project_a = base_path / "project-alpha"
            project_b = base_path / "project-beta"
            fake_home = base_path / "fake-home"
            project_a.mkdir()
            project_b.mkdir()
            build_fake_agent_home(fake_home, project_a, project_b)

            res = subprocess.run(
                [sys.executable, str(DISCOVER), "--workspace", str(project_a), "--home-dir", str(fake_home)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["mode"], "list_only")
            self.assertEqual(data["discovered_count"], 3)
            agents = {item["agent"] for item in data["discovered_sessions"]}
            self.assertEqual(agents, {"claude-code", "codex", "opencode"})
            # Must NEVER leak body content in list-only mode or Project B data or raw home path
            self.assertNotIn("优化订单幂等重试逻辑", res.stdout)
            self.assertNotIn("PROJECT_B_CONFIDENTIAL_TOPIC", res.stdout)
            self.assertNotIn("OTHER_PROJECT_SECRET", res.stdout)
            self.assertNotIn("UNRELATED_OPENCODE_SESSION", res.stdout)
            self.assertNotIn("fake-home", res.stdout)

    def test_extract_redacts_secrets_paths_and_skips_tool_outputs(self):
        with tempfile.TemporaryDirectory() as base:
            base_path = Path(base)
            project_a = base_path / "project-alpha"
            project_b = base_path / "project-beta"
            fake_home = base_path / "fake-home"
            project_a.mkdir()
            project_b.mkdir()
            build_fake_agent_home(fake_home, project_a, project_b)

            res = subprocess.run(
                [
                    sys.executable, str(DISCOVER),
                    "--workspace", str(project_a),
                    "--home-dir", str(fake_home),
                    "--extract",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(len(data["chat_sources"]), 3)
            joined = res.stdout
            self.assertIn("优化订单幂等重试逻辑", joined)
            self.assertIn("排查导出任务超时", joined)
            self.assertIn("梳理年度架构演进文档", joined)
            # Zero tool output dumps, zero Project B leaks, zero raw PII/secrets/paths
            self.assertNotIn("RAW_TOOL_DUMP_MUST_NOT_APPEAR", joined)
            self.assertNotIn("PROJECT_B_CONFIDENTIAL_TOPIC", joined)
            self.assertNotIn("alice@example.com", joined)
            self.assertNotIn("xyz999", joined)
            self.assertNotIn("13900139000", joined)
            self.assertNotIn("C:\\Users\\dev\\secret", joined)
            self.assertNotIn("/Users/alice/secret.txt", joined)
            self.assertIn("<redacted-email>", joined)
            self.assertIn("<redacted-secret>", joined)
            self.assertIn("<redacted-phone>", joined)
            self.assertIn("<redacted-path>", joined)

    def test_scan_workspace_two_step_opt_in_and_strict_validation(self):
        with tempfile.TemporaryDirectory() as base:
            base_path = Path(base)
            project_a = base_path / "project-alpha"
            project_b = base_path / "project-beta"
            fake_home = base_path / "fake-home"
            out_dir = base_path / "outputs"
            project_a.mkdir()
            project_b.mkdir()
            out_dir.mkdir()
            (project_a / "notes.md").write_text("# 项目笔记\n完成初版规划。\n", encoding="utf-8")
            build_fake_agent_home(fake_home, project_a, project_b)

            # Step 1a: --discover-local-chats reports metadata count WITHOUT reading bodies
            disc_res = subprocess.run(
                [
                    sys.executable, str(SCAN_WORKSPACE),
                    "--workspace", str(project_a),
                    "--discover-local-chats",
                    "--agent-home", str(fake_home),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(disc_res.returncode, 0, disc_res.stderr)
            disc_data = json.loads(disc_res.stdout)
            self.assertEqual(disc_data["scan_meta"]["discovered_local_chats_count"], 3)
            self.assertFalse(disc_data["scan_meta"]["local_chats_included"])
            self.assertEqual(disc_data["observed_stats"]["chats_scanned"], 0)

            # Step 1b: Explicit --include-local-chats imports redacted digests into modules & chat_sources
            ws_json = out_dir / "ws.json"
            inc_res = subprocess.run(
                [
                    sys.executable, str(SCAN_WORKSPACE),
                    "--workspace", str(project_a),
                    "--include-local-chats",
                    "--agent-home", str(fake_home),
                    "--out-file", str(ws_json),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(inc_res.returncode, 0, inc_res.stderr)
            ws_data = json.loads(ws_json.read_text(encoding="utf-8"))
            self.assertTrue(ws_data["scan_meta"]["local_chats_included"])
            self.assertEqual(ws_data["observed_stats"]["chats_scanned"], 3)
            codex_chat = next(item for item in ws_data["chat_sources"] if item["agent"] == "codex")

            # Step 2 + 3: Curate confirm & strictly validate report citing imported local codex chat
            confirmed_json = out_dir / "confirmed.json"
            curate_res = subprocess.run(
                [sys.executable, str(CURATE), "--input", str(ws_json), "--confirm", "--plan-out", str(confirmed_json)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(curate_res.returncode, 0, curate_res.stderr)
            report = out_dir / "report.md"
            report.write_text(
                f"# 年度总结\n- 排查导出任务超时并拆分异步队列 [[{codex_chat['source_id']}]].\n",
                encoding="utf-8",
            )
            val_res = subprocess.run(
                [sys.executable, str(VALIDATE), "--report", str(report), "--evidence", str(confirmed_json), "--strict"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(val_res.returncode, 0, val_res.stdout)


if __name__ == "__main__":
    unittest.main()
