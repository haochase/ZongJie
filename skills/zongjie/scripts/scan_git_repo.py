#!/usr/bin/env python3
"""Read-only Git evidence scanner for the zongjie V0.1 Alpha."""

import argparse
import datetime
import fnmatch
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path


SENSITIVE_PATTERNS = [
    ".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*",
    "id_ed25519*", "secret", "secret.*", "secrets", "secrets.*",
    "*secret*.env", "*secret*.txt", "*secret*.json", "*secret*.yaml", "*secret*.yml",
    "token", "token.*", "*token*.env", "*token*.txt", "*token*.json",
    "*token*.yaml", "*token*.yml", "password", "password.*", "*password*.env",
    "*password*.txt", "*password*.json", "*password*.yaml", "*password*.yml",
    "credential", "credentials", "credential.*", "credentials.*", "*credential*.env",
    "*credential*.txt", "*credential*.json", "*credential*.yaml", "*credential*.yml",
    "*.secret", "*.token", "*.password", "*.credential",
    ".npmrc", ".pypirc", ".netrc",
]
RUNTIME_PATH_SEGMENTS = {".opencode", ".claude", ".codex", ".agents"}
BUDGETS = {
    "compact": {"events": 5, "docs": 4, "excerpt": 240},
    "standard": {"events": 10, "docs": 8, "excerpt": 500},
    "detailed": {"events": 20, "docs": 16, "excerpt": 1000},
}
HEADER_SEPARATOR = "\x1f"
RECORD_SEPARATOR = "\x1e"
EMAIL_PATTERN = re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
SECRET_PATTERN = re.compile(
    r"\b(api[_-]?key|token|secret|password|credential)\b\s*[:=]\s*[^\s,;]+",
    re.IGNORECASE,
)
PHONE_PATTERN = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
WINDOWS_PATH_PATTERN = re.compile(r"\b[A-Za-z]:\\[^\s,;)]+")
UNIX_HOME_PATH_PATTERN = re.compile(r"/(?:Users|home)/[^\s,;)]+")


class ScanError(Exception):
    """An expected, user-facing scan failure."""


def run_git(repo, arguments, check=False):
    command = ["git", "-c", "core.quotepath=false"] + list(arguments)
    result = subprocess.run(
        command, cwd=str(repo), shell=False, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if check and result.returncode != 0:
        message = result.stderr.strip() or "git command failed"
        raise ScanError(message)
    return result


def sensitive_path(path):
    normalized = str(path).replace("\\", "/")
    for segment in normalized.split("/"):
        lowered = segment.lower()
        if any(fnmatch.fnmatchcase(lowered, pattern.lower()) for pattern in SENSITIVE_PATTERNS):
            return True
    return False


def runtime_path(path):
    normalized = str(path).replace("\\", "/")
    return any(segment.lower() in RUNTIME_PATH_SEGMENTS for segment in normalized.split("/"))


def normalize_path(path):
    normalized = str(path).replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def in_subpath(path, subpath):
    if not subpath:
        return True
    path = normalize_path(path)
    subpath = normalize_path(subpath).rstrip("/")
    return path == subpath or path.startswith(subpath + "/")


def parse_date(value, option):
    if not value:
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError as exc:
        raise ScanError("%s must use YYYY-MM-DD" % option) from exc


def parse_log(output):
    commits = []
    current = None
    marker = "__ZONGJIE_RECORD_SEPARATOR__"
    # The delimiter is emitted before each commit's name-only paths. A later
    # commit header can therefore occur after paths from the previous chunk.
    for raw_line in output.replace(RECORD_SEPARATOR, "\n" + marker + "\n").splitlines():
        line = raw_line.rstrip("\r")
        if not line or line == marker:
            continue
        fields = line.split(HEADER_SEPARATOR)
        if len(fields) == 5:
            if current:
                commits.append(current)
            current = {
                "sha": fields[0], "author_name": fields[1],
                "author_email": fields[2], "date": fields[3],
                "title": fields[4], "paths": [],
            }
        elif current is not None:
            current["paths"].append(normalize_path(line))
    if current:
        commits.append(current)
    return commits


def commit_display(commit):
    return "%s <%s>" % (commit["author_name"], commit["author_email"])


def classify_author(author):
    lowered = author.strip().lower()
    if any(token in lowered for token in ("bot", "dependabot", "renovate", "github-actions",
                                          "noreply", "daemon", "scripty")):
        return "automation"
    return "human_or_unclassified"


def author_matches(commit, filters):
    if not filters:
        return False
    values = {
        commit["author_name"].strip().lower(),
        commit["author_email"].strip().lower(),
        commit_display(commit).strip().lower(),
    }
    for item in filters:
        wanted = item.strip().lower()
        if wanted in values or wanted in commit_display(commit).lower():
            return True
    return False


def author_filter_from_config(repo):
    values = []
    for key in ("user.name", "user.email"):
        result = run_git(repo, ["config", "--get", key])
        value = result.stdout.strip()
        if value:
            values.append(value)
    return values


def module_names(paths):
    modules = set()
    for path in paths:
        parts = normalize_path(path).split("/")
        if len(parts) > 1:
            modules.add("/".join(parts[:2]) if len(parts) > 2 else parts[0])
        elif parts and parts[0]:
            modules.add(parts[0])
    return sorted(modules, key=lambda item: (item.lower(), item))


def quality_for(title):
    stripped = title.strip()
    lowered = stripped.lower()
    if (re.fullmatch(r"\d+", stripped) or lowered in {"update", "fix", "fix bug", "wip", "typo"}
            or len(stripped) <= 3):
        return "low"
    if re.match(r"^(feat|fix|perf|refactor)(\([^)]*\))?!?:\s*.+", stripped, re.I):
        return "high"
    return "medium"


def rank_commit(commit, paths):
    title = commit["title"].strip()
    score = 0
    signals = []
    if re.match(r"^(feat|fix|perf|refactor)(\([^)]*\))?!?:\s*.+", title, re.I):
        score += 4
        signals.append("conventional_commit")
    if re.search(r"\b(v?\d+\.\d+(?:\.\d+)?)\b", title, re.I):
        score += 2
        signals.append("version_signal")
    if len(module_names(paths)) > 1:
        score += 1
        signals.append("multi_module_focus")
    if quality_for(title) == "low":
        score -= 3
        signals.append("low_quality_message")
    return score, signals, quality_for(title)


def redact_sensitive_text(value):
    value = re.sub(
        r"-----BEGIN [^-]+ PRIVATE KEY-----.*?-----END [^-]+ PRIVATE KEY-----",
        "<redacted-private-key>", str(value), flags=re.IGNORECASE | re.DOTALL,
    )
    value = SECRET_PATTERN.sub(lambda match: match.group(1) + "=<redacted-secret>", value)
    value = EMAIL_PATTERN.sub("<redacted-email>", value)
    value = PHONE_PATTERN.sub("<redacted-phone>", value)
    value = WINDOWS_PATH_PATTERN.sub("<redacted-path>", value)
    return UNIX_HOME_PATH_PATTERN.sub("<redacted-path>", value)


def extract_doc_context(path, cap, redact=False):
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return [], "", 0, 0, 0
    headings = []
    lines = text.splitlines()
    for line in lines:
        match = re.match(r"^\s{0,3}(#{1,6})\s+(.+?)\s*$", line)
        if match:
            headings.append(match.group(2))
    if redact:
        headings = [redact_sensitive_text(item) for item in headings]
    excerpt = " ".join(line.strip() for line in lines if line.strip())[:cap]
    if redact:
        excerpt = redact_sensitive_text(excerpt)
    excerpt_line_start = 0
    excerpt_line_end = 0
    consumed = 0
    for index, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        if excerpt_line_start == 0:
            excerpt_line_start = index
        consumed += len(line.strip()) + 1
        excerpt_line_end = index
        if consumed >= cap:
            break
    return headings[:20], excerpt, len(lines), excerpt_line_start, excerpt_line_end


def release_markers(repo, since, until):
    result = run_git(repo, [
        "tag", "--sort=-creatordate",
        "--format=%(refname:short)|%(creatordate:iso-strict)",
    ])
    markers = []
    for line in result.stdout.splitlines():
        fields = line.split("|", 1)
        if len(fields) != 2:
            continue
        name, date_text = fields
        try:
            marker_date = datetime.date.fromisoformat(date_text[:10])
        except ValueError:
            continue
        if since and marker_date < since:
            continue
        if until and marker_date > until:
            continue
        markers.append({"tag": name, "date": date_text, "source_type": "observed"})
        if len(markers) >= 20:
            break
    return markers


def auto_documents(tracked, subpath):
    candidates = set()
    for tracked_path in tracked:
        relative = normalize_path(tracked_path)
        name = Path(relative).name.lower()
        root_doc = "/" not in relative and (name.startswith("readme") or name.startswith("changelog"))
        docs_doc = relative.startswith("docs/") and Path(relative).suffix.lower() in {".md", ".txt"}
        if (root_doc or docs_doc) and (root_doc or in_subpath(relative, subpath)):
            if not sensitive_path(relative) and not runtime_path(relative):
                candidates.add(relative)
    return candidates


def git_tracked(repo):
    result = run_git(repo, ["ls-files", "-z"])
    return [normalize_path(item) for item in result.stdout.split("\x00") if item]


def document_modified_by_author(repo, doc, commits):
    for commit in commits:
        if doc in commit["paths"]:
            return True
    return False


def redact_identity(value):
    """Hide email addresses while preserving a readable author name."""
    value = str(value)
    if "<" in value and ">" in value:
        return re.sub(r"<[^>]+>", "<redacted>", value)
    if re.search(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b", value):
        return "<redacted>"
    return value


def redact_text(value):
    return redact_sensitive_text(value)


def build_scan(args):
    started = time.perf_counter()
    privacy_mode = getattr(args, "privacy", "strict")
    strict_privacy = privacy_mode == "strict"
    repo = Path(args.repo).expanduser().resolve()
    if not repo.exists() or not repo.is_dir():
        raise ScanError("repo path does not exist or is not a directory")
    check = run_git(repo, ["rev-parse", "--is-inside-work-tree"])
    if check.returncode != 0 or check.stdout.strip() != "true":
        raise ScanError("repo is not a Git work tree")
    root_result = run_git(repo, ["rev-parse", "--show-toplevel"])
    if root_result.returncode != 0:
        raise ScanError("unable to resolve the Git work-tree root")
    try:
        git_root = Path(root_result.stdout.strip()).expanduser().resolve()
    except OSError as exc:
        raise ScanError("unable to resolve the Git work-tree root") from exc
    if git_root != repo:
        raise ScanError(
            "repo path must be the Git work-tree root; use --subpath to scan a directory inside it"
        )
    since = parse_date(args.since, "--since")
    until = parse_date(args.until, "--until")
    if since and until and since > until:
        raise ScanError("--since must be earlier than or equal to --until")
    subpath = normalize_path(args.subpath) if args.subpath else None
    raw_result = run_git(repo, [
        "log", "--no-merges", "--date=iso-strict",
        "--format=%H%x1f%an%x1f%ae%x1f%aI%x1f%s%x1e",
        "--name-only", "--since=" + args.since if args.since else "--since=1970-01-01",
        "--until=" + (args.until + " 23:59:59" if args.until else "now"),
    ])
    if raw_result.returncode != 0:
        if "does not have any commits" in raw_result.stderr.lower():
            commits = []
        else:
            raise ScanError(raw_result.stderr.strip() or "unable to read Git history")
    else:
        commits = parse_log(raw_result.stdout)
    all_commits = []
    scoped_commits = []
    excluded_count = 0
    excluded_runtime_count = 0
    for commit in commits:
        original_paths = list(commit["paths"])
        commit_paths = [path for path in original_paths if in_subpath(path, subpath)]
        all_clean_paths = []
        for path in original_paths:
            if runtime_path(path):
                if in_subpath(path, subpath):
                    excluded_runtime_count += 1
                continue
            if sensitive_path(path):
                if in_subpath(path, subpath):
                    excluded_count += 1
            else:
                all_clean_paths.append(path)
        all_commits.append(dict(commit, paths=all_clean_paths))
        if not commit_paths and subpath:
            continue
        clean_paths = []
        for path in commit_paths:
            if runtime_path(path):
                continue
            if sensitive_path(path):
                # The path was counted while building all_commits.
                continue
            else:
                clean_paths.append(path)
        commit["paths"] = clean_paths
        scoped_commits.append(commit)

    top_counter = Counter(commit_display(commit) for commit in scoped_commits)
    top_authors = [{"author": name, "commits": count}
                   for name, count in sorted(top_counter.items(), key=lambda pair: (-pair[1], pair[0].lower()))[:5]]
    for author in top_authors:
        author["classification"] = classify_author(author["author"])
    warnings = []
    if not commits:
        warnings.append("repository has no commits in the requested window")
    explicit_authors = list(args.author or [])
    local_config = author_filter_from_config(repo)
    if explicit_authors:
        selected_filters = explicit_authors
    elif len(top_authors) <= 1:
        selected_filters = local_config or ([top_authors[0]["author"]] if top_authors else [])
    else:
        selected_filters = [author["author"] for author in top_authors if any(
            value.lower() in author["author"].lower() for value in local_config
        ) for _ in [0]]
        if selected_filters:
            warnings.append("multiple authors exist; local Git identity was used, add --author values if aliases were missed")
        else:
            warnings.append("multiple authors exist and local Git identity matches none; specify --author to attribute personal work")
    matched = [commit for commit in scoped_commits if author_matches(commit, selected_filters)]
    if selected_filters and not matched and top_authors:
        warnings.append("author filter matched 0 commits; repo_top_authors: " + ", ".join(item["author"] for item in top_authors))
    if excluded_count:
        warnings.append("sensitive paths were skipped")
    if excluded_runtime_count:
        warnings.append("agent runtime paths were skipped")
    if len(top_authors) > 1 and not selected_filters:
        matched = []
    matched_all = [commit for commit in all_commits if author_matches(commit, selected_filters)]

    budget = BUDGETS[args.budget]
    event_rows = []
    for commit in matched:
        score, signals, quality = rank_commit(commit, commit["paths"])
        source_id = "event:" + commit["sha"]
        event_rows.append({
            "source_id": source_id, "commit": commit["sha"], "date": commit["date"],
            "author": redact_identity(commit_display(commit)) if strict_privacy else commit_display(commit),
            "author_classification": classify_author(commit_display(commit)),
            "title": redact_sensitive_text(commit["title"]) if strict_privacy else commit["title"],
            "files_touched": len(commit["paths"]),
            "source_type": "observed",
            "source_refs": [source_id],
            "touched_paths_sample": [
                redact_sensitive_text(path) if strict_privacy else path
                for path in sorted(commit["paths"])[:20]
            ],
            "candidate_modules": module_names(commit["paths"]),
            "signal_quality": quality, "signals": signals, "rank_score": score,
        })
    event_rows.sort(key=lambda row: (-row["rank_score"], row["date"], row["commit"]))
    events = event_rows[:budget["events"]]
    all_paths = {path for commit in matched for path in commit["paths"]}
    active_weeks = {
        datetime.date.fromisoformat(commit["date"][:10]).isocalendar()[:2]
        for commit in matched
    }
    stats = {
        "commits_scanned": len(matched), "files_touched": len(all_paths),
        "active_weeks": len(active_weeks), "candidate_modules": module_names(all_paths),
        "candidate_events_total": len(event_rows),
        "candidate_events_returned": len(events),
        "candidate_events_omitted": max(0, len(event_rows) - len(events)),
    }

    tracked = set(git_tracked(repo))
    docs = set(auto_documents(tracked, subpath))
    explicit_relative = set()
    for requested in args.doc or []:
        requested_path = Path(requested)
        if requested_path.is_absolute():
            candidate = requested_path.resolve()
        else:
            candidate = (repo / requested_path).resolve()
        try:
            relative = normalize_path(candidate.relative_to(repo))
        except ValueError:
            warnings.append("explicit document path escapes --repo and was skipped")
            continue
        if sensitive_path(relative):
            warnings.append("sensitive document path was skipped")
            excluded_count += 1
            continue
        if runtime_path(relative):
            warnings.append("agent runtime document path was skipped")
            excluded_runtime_count += 1
            continue
        if candidate.is_file():
            docs.add(relative)
            explicit_relative.add(relative)
    doc_rows = []
    for relative in sorted(docs, key=lambda value: (value.lower(), value)):
        if sensitive_path(relative) or (tracked and relative not in tracked and relative not in explicit_relative):
            continue
        headings, excerpt, line_count, excerpt_line_start, excerpt_line_end = extract_doc_context(
            repo / relative, budget["excerpt"], redact=strict_privacy
        )
        period_modified = document_modified_by_author(repo, relative, matched_all)
        doc_rows.append({
            "source_id": "doc:" + relative,
            "path": relative,
            "role": "period_modified_evidence" if period_modified else "background_context_only",
            "headings": headings, "excerpt": excerpt,
            "line_count": line_count,
            "excerpt_line_start": excerpt_line_start,
            "excerpt_line_end": excerpt_line_end,
            "source_refs": ["doc:" + relative],
        })
    doc_rows.sort(key=lambda item: (
        0 if item["role"] == "period_modified_evidence" and "/" not in item["path"] and (
            item["path"].lower().startswith("readme") or
            item["path"].lower().startswith("changelog")
        ) else
        1 if item["role"] == "period_modified_evidence" else
        2 if "/" not in item["path"] and (
            item["path"].lower().startswith("readme") or
            item["path"].lower().startswith("changelog")
        ) else 3,
        item["path"].lower(), item["path"],
    ))
    doc_rows = doc_rows[:budget["docs"]]

    metrics = {
        "commits_input": len(scoped_commits), "events_output": len(events),
        "event_rows_total": len(event_rows), "documents_output": len(doc_rows),
        "output_bytes": 0, "duration_ms": 0,
    }
    public_warnings = [redact_text(item) for item in warnings] if strict_privacy else warnings
    public_top_authors = []
    for author in top_authors:
        public_author = redact_identity(author["author"]) if strict_privacy else author["author"]
        public_top_authors.append({"author": public_author, "commits": author["commits"],
                                  "classification": author["classification"]})
    public_filters = [redact_identity(value) for value in selected_filters] if strict_privacy else selected_filters
    scan_meta = {
        "repo": "<repo>" if strict_privacy else str(repo), "author_filter": public_filters,
        "privacy_mode": privacy_mode,
        "time_range": {"since": args.since, "until": args.until},
        "subpath": redact_sensitive_text(subpath) if strict_privacy and subpath else subpath,
        "warnings": public_warnings,
        "repo_top_authors": public_top_authors,
        "author_filter_classification": [
            {"author": redact_identity(value) if strict_privacy else value,
             "classification": classify_author(value)}
            for value in selected_filters
        ],
        "release_markers": release_markers(repo, since, until),
        "excluded_patterns": SENSITIVE_PATTERNS,
        "excluded_sensitive_count": excluded_count,
        "excluded_runtime_count": excluded_runtime_count, "budget": args.budget,
        "metrics": metrics,
    }
    result = {
        "scan_meta": scan_meta, "observed_stats": stats,
        "candidate_events": events, "document_sources": doc_rows,
    }
    duration_ms = int((time.perf_counter() - started) * 1000)
    metrics["duration_ms"] = duration_ms
    encoded = ""
    for _ in range(4):
        encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        metrics["output_bytes"] = len(encoded.encode("utf-8"))
    return result, encoded


def sanitized_result(result, out_file):
    meta = result["scan_meta"]
    return {
        "status": "ok",
        "out_file": "<out-file>" if meta.get("privacy_mode") == "strict" else str(out_file),
        "privacy_mode": meta.get("privacy_mode", "standard"),
        "commits_scanned": result["observed_stats"]["commits_scanned"],
        "candidate_events_count": len(result["candidate_events"]),
        "document_sources_count": len(result["document_sources"]),
        "warnings_count": len(meta["warnings"]),
    }


def build_parser():
    parser = argparse.ArgumentParser(description="Scan a local Git repository for review evidence")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--author", action="append")
    parser.add_argument("--since")
    parser.add_argument("--until")
    parser.add_argument("--subpath")
    parser.add_argument("--doc", action="append")
    parser.add_argument("--budget", choices=sorted(BUDGETS), default="standard")
    parser.add_argument("--privacy", choices=("standard", "strict"), default="strict",
                        help="strict mode (default) redacts repository path, author email, and sensitive excerpts")
    parser.add_argument("--out-file")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result, encoded = build_scan(args)
        if args.out_file:
            out_file = Path(args.out_file).expanduser().resolve()
            repo = Path(args.repo).expanduser().resolve()
            try:
                out_file.relative_to(repo)
            except ValueError:
                pass
            else:
                raise ScanError("--out-file must be outside --repo to preserve read-only scanning")
            out_file.parent.mkdir(parents=True, exist_ok=True)
            # Binary UTF-8 writing keeps the measured byte count independent of
            # Windows text-mode newline translation.
            out_file.write_bytes(encoded.encode("utf-8"))
            print(json.dumps(sanitized_result(result, out_file), ensure_ascii=False))
        else:
            print(encoded, end="")
        return 0
    except ScanError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2
    except OSError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
