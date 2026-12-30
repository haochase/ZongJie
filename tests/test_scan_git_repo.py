import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "scan_git_repo.py"


class GitFixture:
    def __init__(self, path):
        self.path = Path(path)
        self.env = os.environ.copy()
        self.env.update({"GIT_AUTHOR_NAME": "Author A", "GIT_AUTHOR_EMAIL": "a@example.com",
                         "GIT_COMMITTER_NAME": "Author A", "GIT_COMMITTER_EMAIL": "a@example.com"})
        self.run("init", "-q")
        self.run("config", "user.name", "Author A")
        self.run("config", "user.email", "a@example.com")

    def run(self, *args, env=None, check=True):
        result = subprocess.run(["git", *args], cwd=self.path, env=env or self.env,
                                text=True, encoding="utf-8", capture_output=True)
        if check and result.returncode:
            raise AssertionError(result.stderr)
        return result

    def commit(self, title, files, date="2026-01-15T12:00:00+00:00", name=None, email=None):
        for relative, content in files.items():
            target = self.path / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        self.run("add", ".")
        env = self.env.copy()
        if name:
            env.update({"GIT_AUTHOR_NAME": name, "GIT_COMMITTER_NAME": name})
        if email:
            env.update({"GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_EMAIL": email})
        env.update({"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
        self.run("commit", "-qm", title, env=env)


def scan(repo, *extra, env=None):
    result = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo), *extra],
                            cwd=ROOT, env=env, text=True, encoding="utf-8", capture_output=True)
    return result.returncode, json.loads(result.stdout), result.stdout


class ScanGitRepoTests(unittest.TestCase):
    def test_chinese_paths_and_messages_are_utf8(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("新增中文模块", {"功能/说明.txt": "内容"})
            code, result, stdout = scan(directory, "--author", "a@example.com")
            self.assertEqual(code, 0)
            self.assertIn("新增中文模块", stdout)
            self.assertIn("功能/说明.txt", stdout)
            self.assertNotIn("\\347", stdout)
            self.assertEqual(result["observed_stats"]["files_touched"], 1)
            self.assertTrue(all(event["source_type"] == "observed"
                                for event in result["candidate_events"]))

    def test_sensitive_paths_are_excluded(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: credentials", {".env": "x", "secrets/api_token.txt": "x", "cert.pem": "x"})
            code, result, stdout = scan(directory, "--author", "a@example.com")
            self.assertEqual(code, 0)
            self.assertGreater(result["scan_meta"]["excluded_sensitive_count"], 0)
            self.assertNotIn("api_token.txt", stdout)
            self.assertNotIn("cert.pem", stdout)
            for event in result["candidate_events"]:
                self.assertNotIn(".env", event["touched_paths_sample"])
            self.assertEqual(result["observed_stats"]["files_touched"], 0)

    def test_normal_source_paths_with_sensitive_words_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: auth and design tokens", {
                "src/tokenizer.py": "x",
                "src/design-tokens.ts": "x",
                "src/secret_filter.ts": "x",
                "src/password_recovery.py": "x",
                "src/credentials_manager.py": "x",
            })
            _, result, _ = scan(directory, "--author", "a@example.com")
            self.assertEqual(result["scan_meta"]["excluded_sensitive_count"], 0)
            self.assertEqual(result["observed_stats"]["files_touched"], 5)

    def test_sensitive_material_extensions_are_excluded(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: private config", {
                "config/service_token.txt": "x",
                "config/credentials.json": "x",
                "config/app.secret": "x",
                "config/passwords.yaml": "x",
            })
            _, result, _ = scan(directory, "--author", "a@example.com")
            self.assertGreater(result["scan_meta"]["excluded_sensitive_count"], 0)
            self.assertEqual(result["observed_stats"]["files_touched"], 0)

    def test_author_safety_and_no_merges(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: personal", {"src/personal.py": "a"})
            fixture.run("checkout", "-qb", "upstream")
            fixture.commit("feat: upstream", {"upstream/file%02d.py" % i: "b" for i in range(15)},
                           name="Author B", email="b@example.com")
            fixture.run("checkout", "-q", "master")
            fixture.run("merge", "--no-ff", "-m", "merge upstream", "upstream")
            code, result, _ = scan(directory, "--author", "a@example.com")
            self.assertEqual(code, 0)
            self.assertEqual(result["observed_stats"]["files_touched"], 1)
            self.assertNotIn("upstream", " ".join(result["observed_stats"]["candidate_modules"]))
            fixture.run("config", "user.name", "Unmatched")
            fixture.run("config", "user.email", "nobody@example.com")
            _, refused, _ = scan(directory)
            self.assertEqual(refused["observed_stats"]["commits_scanned"], 0)
            self.assertTrue(any("specify --author" in item for item in refused["scan_meta"]["warnings"]))

    def test_git_subdirectory_is_rejected_as_repo_path(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: root work", {"src/root.py": "x"})
            nested = Path(directory) / "src"
            code, result, stdout = scan(nested, "--author", "a@example.com")
            self.assertNotEqual(code, 0)
            self.assertEqual(result["status"], "error")
            self.assertIn("Git work-tree root", result["error"])
            self.assertNotIn("Traceback", stdout)

    def test_global_identity_selects_one_author_and_warns_about_aliases(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as config_directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: A work", {"a.txt": "a"})
            fixture.commit("feat: B work", {"b.txt": "b"}, name="Author B", email="b@example.com")
            fixture.run("config", "--local", "--unset-all", "user.name", check=False)
            fixture.run("config", "--local", "--unset-all", "user.email", check=False)
            global_config = Path(config_directory) / "gitconfig"
            fixture.run("config", "--file", str(global_config), "user.name", "Author B")
            fixture.run("config", "--file", str(global_config), "user.email", "b@example.com")
            env = fixture.env.copy()
            env["GIT_CONFIG_GLOBAL"] = str(global_config)
            _, result, _ = scan(directory, env=env)
            self.assertEqual(result["observed_stats"]["commits_scanned"], 1)
            self.assertEqual(result["candidate_events"][0]["author"], "Author B <redacted>")
            self.assertTrue(any("multiple authors exist" in warning
                                for warning in result["scan_meta"]["warnings"]))

    def test_multiple_author_values_combine(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: work", {"a.txt": "a"})
            fixture.commit("fix: personal", {"b.txt": "b"}, name="Author A", email="personal@example.com")
            code, result, _ = scan(directory, "--author", "a@example.com", "--author", "personal@example.com")
            self.assertEqual(code, 0)
            self.assertEqual(result["observed_stats"]["commits_scanned"], 2)

    def test_time_subpath_and_document_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: old", {"README.md": "# Old"}, date="2025-01-01T12:00:00+00:00")
            fixture.commit("docs: changelog", {"CHANGELOG.md": "# Current", "src/current.py": "x"},
                           date="2026-02-01T12:00:00+00:00")
            fixture.commit("feat: outside", {"other/out.py": "x"}, date="2026-02-02T12:00:00+00:00")
            _, result, _ = scan(directory, "--author", "a@example.com", "--since", "2026-01-01",
                                "--until", "2026-12-31", "--subpath", "src")
            self.assertEqual(result["observed_stats"]["commits_scanned"], 1)
            roles = {item["path"]: item["role"] for item in result["document_sources"]}
            self.assertEqual(roles["README.md"], "background_context_only")
            self.assertEqual(roles["CHANGELOG.md"], "period_modified_evidence")

    def test_evidence_ids_coverage_and_document_line_ranges(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: documented change", {"README.md": "# Title\n\nBody\n"})
            fixture.run("tag", "v1.0.0")
            _, result, _ = scan(directory, "--author", "a@example.com")
            event = result["candidate_events"][0]
            document = result["document_sources"][0]
            self.assertEqual(event["source_id"], "event:" + event["commit"])
            self.assertEqual(event["source_refs"], [event["source_id"]])
            self.assertEqual(event["author_classification"], "human_or_unclassified")
            self.assertEqual(document["source_id"], "doc:README.md")
            self.assertEqual(document["source_refs"], ["doc:README.md"])
            self.assertGreaterEqual(document["line_count"], 3)
            self.assertEqual(result["observed_stats"]["candidate_events_total"], 1)
            self.assertEqual(result["observed_stats"]["candidate_events_omitted"], 0)
            self.assertEqual(result["scan_meta"]["release_markers"][0]["tag"], "v1.0.0")

    def test_automation_author_classification(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("chore: sync", {"po/messages.po": "x"},
                           name="l10n daemon script", email="scripty@example.com")
            _, result, _ = scan(directory, "--author", "scripty@example.com")
            self.assertEqual(result["candidate_events"][0]["author_classification"], "automation")
            self.assertEqual(result["scan_meta"]["author_filter_classification"][0]["classification"],
                             "automation")

    def test_active_weeks_use_iso_week_pairs(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: week one", {"one.txt": "1"}, date="2026-12-01T12:00:00+00:00")
            fixture.commit("feat: week three", {"three.txt": "3"}, date="2026-12-15T12:00:00+00:00")
            _, result, _ = scan(directory, "--author", "a@example.com")
            self.assertEqual(result["observed_stats"]["active_weeks"], 2)

    def test_document_discovery_uses_tracked_files_and_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            files = {"README.md": "# Root", "CHANGELOG.md": "# Changes"}
            files.update({"docs/doc%02d.md" % i: "# Doc %02d" % i for i in range(10)})
            fixture.commit("docs: add docs", files)
            untracked = Path(directory) / "node_modules" / "README.md"
            untracked.parent.mkdir(parents=True)
            untracked.write_text("# Untracked dependency", encoding="utf-8")
            _, compact, _ = scan(directory, "--author", "a@example.com", "--budget", "compact")
            self.assertLessEqual(len(compact["document_sources"]), 4)
            paths = [item["path"] for item in compact["document_sources"]]
            self.assertNotIn("node_modules/README.md", paths)
            self.assertEqual(paths[:2], ["CHANGELOG.md", "README.md"])

    def test_utf8_bom_is_removed_from_document_context(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            target = Path(directory) / "README.md"
            target.write_bytes(b"\xef\xbb\xbf# Title\n\nBody text\n")
            fixture.run("add", "README.md")
            fixture.run("commit", "-qm", "docs: bom heading")

            _, result, _ = scan(directory, "--author", "a@example.com")

            document = next(item for item in result["document_sources"] if item["path"] == "README.md")
            self.assertEqual(document["headings"], ["Title"])
            self.assertNotIn("\ufeff", document["excerpt"])

    def test_low_quality_messages_are_flagged(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("update", {"x.txt": "x"})
            fixture.commit("111", {"y.txt": "y"})
            _, result, _ = scan(directory, "--author", "a@example.com")
            self.assertTrue(all(event["signal_quality"] == "low" for event in result["candidate_events"]))

    def test_out_file_air_gap_and_determinism(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as output_directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: private module title", {"module/feature.py": "x", "README.md": "# Private heading"})
            output = Path(output_directory) / "preview.json"
            code, status, stdout = scan(directory, "--author", "a@example.com", "--out-file", str(output))
            self.assertEqual(code, 0)
            self.assertEqual(status["status"], "ok")
            self.assertNotIn("private module title", stdout)
            self.assertNotIn("module/feature.py", stdout)
            self.assertNotIn("Private heading", stdout)
            first = json.loads(output.read_text(encoding="utf-8"))
            _, second, _ = scan(directory, "--author", "a@example.com")
            first["scan_meta"]["metrics"].pop("duration_ms", None)
            second["scan_meta"]["metrics"].pop("duration_ms", None)
            self.assertEqual(first, second)

    def test_strict_privacy_redacts_repo_path_and_author_email(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: private workspace", {"README.md": "# Private"})
            code, result, _ = scan(directory, "--privacy", "strict")
            self.assertEqual(code, 0)
            self.assertEqual(result["scan_meta"]["privacy_mode"], "strict")
            self.assertEqual(result["scan_meta"]["repo"], "<repo>")
            self.assertEqual(result["scan_meta"]["author_filter"], ["Author A", "<redacted>"])
            self.assertEqual(result["candidate_events"][0]["author"], "Author A <redacted>")
            self.assertEqual(result["scan_meta"]["repo_top_authors"][0]["author"], "Author A <redacted>")

    def test_strict_privacy_redacts_sensitive_document_excerpt(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("docs: private notes", {
                "README.md": (
                    "# Notes\n"
                    "# Contact alice@example.com\n"
                    "Contact alice@example.com. API_KEY=abc123. Phone 13800138000.\n"
                    "Local path E:\\private\\notes.md\n"
                )
            })
            code, result, _ = scan(directory, "--privacy", "strict")
            self.assertEqual(code, 0)
            excerpt = result["document_sources"][0]["excerpt"]
            self.assertNotIn("alice@example.com", excerpt)
            self.assertNotIn("abc123", excerpt)
            self.assertNotIn("13800138000", excerpt)
            self.assertNotIn("E:\\private\\notes.md", excerpt)
            self.assertIn("<redacted-email>", excerpt)
            self.assertIn("<redacted-secret>", excerpt)
            self.assertIn("<redacted-phone>", excerpt)
            self.assertIn("<redacted-path>", excerpt)
            self.assertNotIn("alice@example.com", " ".join(result["document_sources"][0]["headings"]))

    def test_agent_runtime_paths_are_excluded_from_work_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: install skill and add source", {
                ".opencode/skills/zongjie/SKILL.md": "runtime instructions",
                ".agents/skills/example/SKILL.md": "runtime instructions",
                "src/export_queue.py": "source work",
            })
            code, result, _ = scan(directory, "--privacy", "strict")
            self.assertEqual(code, 0)
            self.assertEqual(result["observed_stats"]["files_touched"], 1)
            paths = result["candidate_events"][0]["touched_paths_sample"]
            self.assertEqual(paths, ["src/export_queue.py"])
            self.assertEqual(result["scan_meta"]["excluded_runtime_count"], 2)
            self.assertTrue(any("agent runtime paths" in warning
                                for warning in result["scan_meta"]["warnings"]))

    def test_default_privacy_mode_is_strict_and_standard_can_be_opted_in(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = GitFixture(directory)
            fixture.commit("feat: privacy default", {"README.md": "# Notes\nContact alice@example.com.\n"})
            code, default_result, _ = scan(directory)
            self.assertEqual(code, 0)
            self.assertEqual(default_result["scan_meta"]["privacy_mode"], "strict")
            self.assertEqual(default_result["scan_meta"]["repo"], "<repo>")
            self.assertEqual(default_result["candidate_events"][0]["author"], "Author A <redacted>")
            self.assertIn("<redacted-email>", default_result["document_sources"][0]["excerpt"])

            code_std, standard_result, _ = scan(directory, "--privacy", "standard")
            self.assertEqual(code_std, 0)
            self.assertEqual(standard_result["scan_meta"]["privacy_mode"], "standard")
            self.assertEqual(standard_result["scan_meta"]["repo"], str(Path(directory).resolve()))
            self.assertEqual(standard_result["candidate_events"][0]["author"], "Author A <a@example.com>")
            self.assertIn("alice@example.com", standard_result["document_sources"][0]["excerpt"])

    def test_non_git_directory_returns_structured_error(self):
        with tempfile.TemporaryDirectory() as directory:
            code, result, stdout = scan(directory)
            self.assertNotEqual(code, 0)
            self.assertEqual(result["status"], "error")
            self.assertNotIn("Traceback", stdout)


if __name__ == "__main__":
    unittest.main()
