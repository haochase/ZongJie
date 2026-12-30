import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_scan_workspace import init_git_workspace


ROOT = Path(__file__).resolve().parents[1]
SCAN_WORKSPACE = ROOT / "skills" / "zongjie" / "scripts" / "scan_workspace.py"
CURATE = ROOT / "skills" / "zongjie" / "scripts" / "curate_summary.py"
VALIDATE = ROOT / "skills" / "zongjie" / "scripts" / "validate_report.py"


class CurateSummaryTests(unittest.TestCase):
    def test_interactive_curation_prunes_excluded_modules_and_validates_all_evidence_types(self):
        with tempfile.TemporaryDirectory() as ws_dir, tempfile.TemporaryDirectory() as out_dir:
            init_git_workspace(ws_dir)
            scan_json = Path(out_dir) / "workspace.json"
            plan_json = Path(out_dir) / "plan.json"
            confirmed_json = Path(out_dir) / "confirmed.json"

            scan_res = subprocess.run(
                [
                    sys.executable, str(SCAN_WORKSPACE),
                    "--workspace", ws_dir,
                    "--author", "alice@example.com",
                    "--author", "bob@example.com",
                    "--budget", "annual",
                    "--out-file", str(scan_json),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(scan_res.returncode, 0, scan_res.stderr)

            # Step 2a: Render initial numbered summary for user micro-operations
            init_res = subprocess.run(
                [
                    sys.executable, str(CURATE),
                    "--input", str(scan_json),
                    "--style", "executive",
                    "--audience", "技术总监",
                    "--plan-out", str(plan_json),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(init_res.returncode, 0, init_res.stderr)
            self.assertTrue(init_res.stdout.startswith("EVIDENCE_REVIEW_REQUIRED"))
            self.assertIn("分模块工作摘要", init_res.stdout)
            self.assertIn("技术总监", init_res.stdout)

            plan = json.loads(plan_json.read_text(encoding="utf-8"))
            bob_mod = next(m for m in plan["modules"] if "Bob Ops" in " ".join(m.get("authors", [])))
            alice_mod = next(m for m in plan["modules"] if "Alice Dev" in " ".join(m.get("authors", [])))

            # Step 2b: Exclude Bob's out-of-scope module, rename Alice's module, add verified note, set custom style, confirm
            curate_res = subprocess.run(
                [
                    sys.executable, str(CURATE),
                    "--input", str(plan_json),
                    "--exclude-module", bob_mod["module_id"],
                    "--rename", f"{alice_mod['module_id']}=支付重试核心专项",
                    "--add-note", f"{alice_mod['module_id']}=上线后重试成功率达到 99.9%（已核对监控）",
                    "--custom-style", "STAR 法则、条理清晰、附带测试日志与效果图位",
                    "--confirm",
                    "--plan-out", str(confirmed_json),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(curate_res.returncode, 0, curate_res.stderr)
            self.assertTrue(curate_res.stdout.startswith("CURATED_OUTLINE_CONFIRMED"))
            self.assertIn("支付重试核心专项", curate_res.stdout)
            self.assertIn("已排除模块", curate_res.stdout)

            # Verify physical pruning in confirmed JSON: Bob's module and commit must be gone
            confirmed = json.loads(confirmed_json.read_text(encoding="utf-8"))
            kept_mod_ids = [m["module_id"] for m in confirmed["modules"]]
            self.assertNotIn(bob_mod["module_id"], kept_mod_ids)
            self.assertIn(alice_mod["module_id"], kept_mod_ids)
            self.assertEqual(confirmed["curation"]["custom_style"], "STAR 法则、条理清晰、附带测试日志与效果图位")
            self.assertFalse(any("invoice" in ev["title"] for ev in confirmed["candidate_events"]))

            # Step 3: Validate an annual report referencing event + doc + chat + log + asset
            ev_id = confirmed["candidate_events"][0]["source_id"]
            doc_id = confirmed["document_sources"][0]["source_id"]
            chat_id = confirmed["chat_sources"][0]["source_id"]
            log_id = confirmed["log_sources"][0]["source_id"]
            asset_id = confirmed["asset_sources"][0]["source_id"]

            report_file = Path(out_dir) / "annual-report.md"
            report_file.write_text(
                "\n".join([
                    "# 年度工作总结",
                    f"- 完成支付重试幂等队列重构 [[{ev_id}]]，同步落盘需求变更 [[{doc_id}]]。",
                    f"- 借助 Agent 协作完成方案拆分 [[{chat_id}]]。",
                    f"- 回归测试 18 项全部通过 [[{log_id}]]，流程图见汇报配图 [[{asset_id}]]。",
                ]) + "\n",
                encoding="utf-8",
            )
            val_res = subprocess.run(
                [
                    sys.executable, str(VALIDATE),
                    "--report", str(report_file),
                    "--evidence", str(confirmed_json),
                    "--strict",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(val_res.returncode, 0, val_res.stdout)
            val_data = json.loads(val_res.stdout)
            self.assertEqual(val_data["status"], "ok")
            self.assertEqual(val_data["metrics"]["references_resolved"], 5)

            # Trying to cite Bob's excluded commit must fail validation!
            bob_ev_id = bob_mod["features"][0]["source_id"]
            bad_report = Path(out_dir) / "bad-report.md"
            bad_report.write_text(f"- 完成了账单导出 [[{bob_ev_id}]]。\n", encoding="utf-8")
            bad_val = subprocess.run(
                [
                    sys.executable, str(VALIDATE),
                    "--report", str(bad_report),
                    "--evidence", str(confirmed_json),
                    "--strict",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(bad_val.returncode, 1)
            self.assertIn("unknown_reference", bad_val.stdout)


if __name__ == "__main__":
    unittest.main()
