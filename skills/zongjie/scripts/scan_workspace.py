#!/usr/bin/env python3
"""Unified read-only workspace evidence scanner for zongjie.

Auto-discovers and aggregates a project directory's engineering traces into
module- and feature-grouped evidence suitable for weekly, retrospective, and
full-year annual reports:
  - Git history (if the workspace is a Git repository)
  - Requirement / design / review / general Markdown & TXT documents
  - User-provided or exported Agent chat logs (strictly redacted)
  - Development & test logs / reports
  - Visual assets (screenshots, diagrams, demo GIFs/videos)
"""

import argparse
import datetime
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

from discover_agent_chats import (
    discover_sessions,
    extract_chat_sources,
    format_public_discovery_list,
)
from scan_documents import collect_files as collect_doc_files, scan as scan_doc_files
from scan_git_repo import (
    BUDGETS as BASE_BUDGETS,
    ScanError,
    build_scan,
    extract_doc_context,
    normalize_path,
    redact_sensitive_text,
    run_git,
    runtime_path,
    sensitive_path,
)


WORKSPACE_BUDGETS = {
    "compact": {"events": 10, "docs": 6, "chats": 4, "logs": 4, "assets": 6, "excerpt": 240},
    "standard": {"events": 30, "docs": 12, "chats": 8, "logs": 8, "assets": 12, "excerpt": 500},
    "detailed": {"events": 80, "docs": 24, "chats": 12, "logs": 12, "assets": 20, "excerpt": 800},
    "annual": {"events": 200, "docs": 40, "chats": 20, "logs": 20, "assets": 30, "excerpt": 800},
}

IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".tox", "dist", "build", "target",
    ".next", ".nuxt", ".cache", ".zongjie", ".tools", ".opencode-tmp",
    ".eval-repos", ".eval-repos-results",
}

DOC_EXTS = {".md", ".markdown", ".txt", ".rst"}
LOG_EXTS = {".log", ".out", ".tap", ".xml", ".json", ".txt", ".md"}
CHAT_EXTS = {".md", ".txt", ".json", ".jsonl"}
ASSET_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".mp4"}

REQUIREMENT_KEYWORDS = ("prd", "requirement", "req", "spec", "rfc", "change", "changelog", "需求", "变更", "规格")
DESIGN_KEYWORDS = ("design", "arch", "architecture", "adr", "proposal", "tech", "设计", "架构", "方案", "接口")
REVIEW_KEYWORDS = ("review", "retro", "meeting", "minutes", "summary", "recap", "weekly", "评审", "复盘", "纪要", "周报", "总结")
LOG_KEYWORDS = ("test", "pytest", "unittest", "jest", "vitest", "junit", "coverage", "benchmark", "perf", "check", "ci", "report", "log", "测试", "验收", "压测", "日志")
CHAT_DIR_KEYWORDS = ("chat", "chats", "chat-logs", "agent-logs", "sessions", "transcripts", "conversations", "ai-logs", "对话", "聊天记录")
CHAT_FILE_KEYWORDS = ("chat", "transcript", "conversation", "session", "prompt-log", "agent-note", "对话", "聊天")

TEST_SUMMARY_LINE = re.compile(
    r"(ran \d+ tests?|passed|failed|error|ok\b|pass\b|fail\b|coverage|acceptance_ok|通过|失败|耗时|qps|p99|p95)",
    re.IGNORECASE,
)


def is_ignored_dir(name):
    lowered = name.lower()
    return lowered in IGNORED_DIRS or lowered.startswith(".opencode-")


def classify_document_kind(relative):
    lowered = relative.lower()
    if any(kw in lowered for kw in REQUIREMENT_KEYWORDS):
        return "requirement_change"
    if any(kw in lowered for kw in DESIGN_KEYWORDS):
        return "design_doc"
    if any(kw in lowered for kw in REVIEW_KEYWORDS):
        return "review_note"
    return "project_doc"


def is_chat_candidate(relative):
    parts = [p.lower() for p in Path(relative).parts]
    filename = parts[-1] if parts else ""
    dirs = parts[:-1]
    if any(d in CHAT_DIR_KEYWORDS for d in dirs):
        return Path(filename).suffix.lower() in CHAT_EXTS
    if Path(filename).suffix.lower() in CHAT_EXTS and any(kw in filename for kw in CHAT_FILE_KEYWORDS):
        return True
    return False


def is_log_candidate(relative):
    lowered = relative.lower()
    suffix = Path(lowered).suffix
    if suffix in {".log", ".out", ".tap"}:
        return True
    if suffix in {".xml", ".json", ".txt", ".md"}:
        parts = [p.lower() for p in Path(lowered).parts]
        if any(d in {"logs", "test-results", "reports", "coverage", "evals"} for d in parts[:-1]):
            return True
        if any(kw in parts[-1] for kw in ("test-report", "junit", "coverage", "benchmark", "replay", "check-log", "测试报告", "测试日志", "验收日志")):
            return True
    return False


def infer_module_key(relative_path):
    parts = [p for p in normalize_path(relative_path).split("/") if p]
    if not parts:
        return "root"
    if parts[0].lower() == "local" and len(parts) >= 2:
        return f"agent-sessions/{parts[1]}"
    if len(parts) == 1:
        return "root"
    top = parts[0]
    if top.lower() in {"src", "lib", "app", "packages", "services", "modules", "skills", "docs", "examples", "evals"} and len(parts) >= 3:
        return f"{top}/{parts[1]}"
    return top


def extract_log_summary(path, max_chars=400, redact=True):
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return "", 0
    lines = raw.splitlines()
    matched = [line.strip() for line in lines if TEST_SUMMARY_LINE.search(line)]
    selected = matched[:8] if matched else [line.strip() for line in lines[:8] if line.strip()]
    summary = " | ".join(selected)
    if len(summary) > max_chars:
        summary = summary[:max_chars].rstrip() + "..."
    if redact:
        summary = redact_sensitive_text(summary)
    return summary, len(lines)


def extract_chat_summary(path, max_chars=500, redact=True):
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return [], "", 0
    lines = raw.splitlines()
    topics = []
    if path.suffix.lower() == ".jsonl":
        for line in lines[:200]:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            role = str(obj.get("role") or obj.get("type") or "").lower()
            content = obj.get("content") or obj.get("text") or obj.get("prompt") or ""
            if isinstance(content, list):
                content = " ".join(str(item.get("text", "")) for item in content if isinstance(item, dict))
            content = str(content).strip()
            if content and (role in {"user", "human", ""} or len(topics) < 5):
                snippet = content.splitlines()[0][:120]
                topics.append(snippet)
            if len(topics) >= 8:
                break
        excerpt = " | ".join(topics)
    elif path.suffix.lower() == ".json":
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, list):
            for item in obj[:30]:
                if isinstance(item, dict):
                    text = str(item.get("content") or item.get("text") or item.get("title") or "").strip()
                    if text:
                        topics.append(text.splitlines()[0][:120])
                if len(topics) >= 8:
                    break
        elif isinstance(obj, dict):
            for key in ("title", "summary", "goal", "topic"):
                if obj.get(key):
                    topics.append(str(obj[key])[:120])
        excerpt = " | ".join(topics) if topics else raw[:max_chars]
    else:
        headings, excerpt, _, _, _ = extract_doc_context(path, max_chars, redact=False)
        topics = headings[:6]
        if not topics:
            for line in lines[:30]:
                stripped = line.strip()
                if stripped and not stripped.startswith("```"):
                    topics.append(stripped[:120])
                if len(topics) >= 5:
                    break
    if len(excerpt) > max_chars:
        excerpt = excerpt[:max_chars].rstrip() + "..."
    if redact:
        topics = [redact_sensitive_text(t) for t in topics]
        excerpt = redact_sensitive_text(excerpt)
    return topics, excerpt, len(lines)


def walk_workspace_files(root):
    discovered = []
    excluded_sensitive = 0
    excluded_runtime = 0

    def _walk(current):
        nonlocal excluded_sensitive, excluded_runtime
        try:
            entries = sorted(current.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            return
        for entry in entries:
            try:
                relative = normalize_path(entry.relative_to(root).as_posix())
            except ValueError:
                continue
            if entry.is_dir():
                if runtime_path(relative):
                    excluded_runtime += 1
                    continue
                if is_ignored_dir(entry.name):
                    continue
                _walk(entry)
            elif entry.is_file():
                if runtime_path(relative):
                    excluded_runtime += 1
                    continue
                if sensitive_path(relative):
                    excluded_sensitive += 1
                    continue
                discovered.append((relative, entry))

    _walk(root)
    return discovered, excluded_sensitive, excluded_runtime


def build_git_evidence_if_available(root, args, budget_cfg):
    probe = run_git(root, ["rev-parse", "--show-toplevel"])
    if probe.returncode != 0:
        return None
    top = Path(probe.stdout.strip()).resolve()
    if top != root.resolve():
        return None
    # Temporarily extend BASE_BUDGETS if annual is requested so scan_git_repo
    # returns enough commits for a full-year module grouping.
    git_budget_name = args.budget
    if git_budget_name not in BASE_BUDGETS:
        BASE_BUDGETS[git_budget_name] = {
            "events": budget_cfg["events"],
            "docs": budget_cfg["docs"],
            "excerpt": budget_cfg["excerpt"],
        }
    git_args = argparse.Namespace(
        repo=str(root),
        author=args.author,
        since=args.since,
        until=args.until,
        subpath=args.subpath,
        doc=args.doc,
        budget=git_budget_name,
        privacy=args.privacy,
        out_file=None,
    )
    result, _ = build_scan(git_args)
    return result


def build_modules(events, docs, chats, logs, assets):
    grouped = defaultdict(lambda: {
        "events": [], "docs": [], "chats": [], "logs": [], "assets": [],
        "authors": set(), "dates": [],
    })

    for ev in events:
        mods = ev.get("candidate_modules") or ["root"]
        primary = mods[0]
        bucket = grouped[primary]
        bucket["events"].append(ev)
        if ev.get("author"):
            bucket["authors"].add(ev["author"])
        if ev.get("date"):
            bucket["dates"].append(ev["date"])

    for doc in docs:
        mod = infer_module_key(doc["path"])
        grouped[mod]["docs"].append(doc)

    for chat in chats:
        mod = infer_module_key(chat["path"])
        grouped[mod]["chats"].append(chat)

    for log in logs:
        mod = infer_module_key(log["path"])
        grouped[mod]["logs"].append(log)

    for asset in assets:
        mod = infer_module_key(asset["path"])
        grouped[mod]["assets"].append(asset)

    # Order modules by richest evidence first
    ordered_keys = sorted(
        grouped.keys(),
        key=lambda k: (
            -(len(grouped[k]["events"]) * 3 + len(grouped[k]["docs"]) * 2 + len(grouped[k]["chats"]) * 2 + len(grouped[k]["logs"]) + len(grouped[k]["assets"])),
            k.lower(),
        ),
    )

    modules = []
    for m_idx, key in enumerate(ordered_keys, start=1):
        bucket = grouped[key]
        mod_id = f"M{m_idx}"
        features = []
        f_idx = 0

        for ev in bucket["events"]:
            f_idx += 1
            features.append({
                "feature_id": f"{mod_id}-F{f_idx}",
                "kind": "git_commit",
                "title": ev.get("title", ""),
                "date": ev.get("date", ""),
                "author": ev.get("author", ""),
                "source_id": ev["source_id"],
                "signal_quality": ev.get("signal_quality", "normal"),
                "paths_sample": ev.get("touched_paths_sample", [])[:6],
                "included": True,
            })
        for doc in bucket["docs"]:
            if doc.get("role") == "background_context_only" and bucket["events"]:
                continue
            f_idx += 1
            heading = doc["headings"][0] if doc.get("headings") else doc["path"]
            features.append({
                "feature_id": f"{mod_id}-F{f_idx}",
                "kind": doc.get("doc_kind", "project_doc"),
                "title": heading,
                "date": doc.get("modified_date", ""),
                "author": "",
                "source_id": doc["source_id"],
                "signal_quality": "normal",
                "paths_sample": [doc["path"]],
                "included": True,
            })
        for chat in bucket["chats"]:
            f_idx += 1
            title = chat["topics"][0] if chat.get("topics") else chat["path"]
            features.append({
                "feature_id": f"{mod_id}-F{f_idx}",
                "kind": "agent_chat",
                "title": title,
                "date": chat.get("modified_date", ""),
                "author": "",
                "source_id": chat["source_id"],
                "signal_quality": "normal",
                "paths_sample": [chat["path"]],
                "included": True,
            })

        dates = sorted(bucket["dates"])
        modules.append({
            "module_id": mod_id,
            "name": key,
            "included": True,
            "authors": sorted(bucket["authors"]),
            "time_span": {"start": dates[0], "end": dates[-1]} if dates else None,
            "counts": {
                "events": len(bucket["events"]),
                "docs": len(bucket["docs"]),
                "chats": len(bucket["chats"]),
                "logs": len(bucket["logs"]),
                "assets": len(bucket["assets"]),
            },
            "features": features,
            "evidence_resources": {
                "docs": [d["source_id"] for d in bucket["docs"]],
                "chats": [c["source_id"] for c in bucket["chats"]],
                "logs": [l["source_id"] for l in bucket["logs"]],
                "assets": [a["source_id"] for a in bucket["assets"]],
            },
            "user_notes": [],
        })
    return modules


def scan_workspace(args):
    started = time.perf_counter()
    root = Path(args.workspace).expanduser().resolve()
    if not root.is_dir():
        raise ScanError("--workspace must point to an existing directory")

    privacy_mode = getattr(args, "privacy", "strict")
    strict_privacy = privacy_mode == "strict"
    budget_cfg = WORKSPACE_BUDGETS[args.budget]

    git_data = build_git_evidence_if_available(root, args, budget_cfg)
    discovered, walk_excl_sensitive, walk_excl_runtime = walk_workspace_files(root)

    warnings = []
    events = []
    doc_by_path = {}
    if git_data:
        events = git_data.get("candidate_events", [])
        warnings.extend(git_data.get("scan_meta", {}).get("warnings", []))
        for doc in git_data.get("document_sources", []):
            doc["doc_kind"] = classify_document_kind(doc["path"])
            doc_by_path[doc["path"]] = doc

    chats = []
    logs = []
    assets = []
    extra_docs = []

    explicit_chats = [Path(p).expanduser().resolve() for p in (args.chat or [])]
    explicit_logs = [Path(p).expanduser().resolve() for p in (args.log or [])]
    explicit_assets = [Path(p).expanduser().resolve() for p in (args.asset or [])]
    seen_chat_paths = set()
    seen_log_paths = set()
    seen_asset_paths = set()

    def _rel_label(path, prefix):
        try:
            return normalize_path(path.relative_to(root).as_posix())
        except ValueError:
            return f"{prefix}/{path.name}"

    for cpath in explicit_chats:
        if cpath.is_file() and not sensitive_path(cpath.name):
            rel = _rel_label(cpath, "external-chat")
            if rel not in seen_chat_paths:
                seen_chat_paths.add(rel)
                topics, excerpt, lc = extract_chat_summary(cpath, budget_cfg["excerpt"], redact=strict_privacy)
                chats.append({
                    "source_id": "chat:" + rel,
                    "source_refs": ["chat:" + rel],
                    "path": rel,
                    "topics": topics,
                    "excerpt": excerpt,
                    "line_count": lc,
                    "modified_date": datetime.date.fromtimestamp(cpath.stat().st_mtime).isoformat(),
                })

    for lpath in explicit_logs:
        if lpath.is_file() and not sensitive_path(lpath.name):
            rel = _rel_label(lpath, "external-log")
            if rel not in seen_log_paths:
                seen_log_paths.add(rel)
                summary, lc = extract_log_summary(lpath, budget_cfg["excerpt"], redact=strict_privacy)
                logs.append({
                    "source_id": "log:" + rel,
                    "source_refs": ["log:" + rel],
                    "path": rel,
                    "summary": summary,
                    "line_count": lc,
                    "modified_date": datetime.date.fromtimestamp(lpath.stat().st_mtime).isoformat(),
                })

    for apath in explicit_assets:
        if apath.is_file() and not sensitive_path(apath.name):
            rel = _rel_label(apath, "external-asset")
            if rel not in seen_asset_paths:
                seen_asset_paths.add(rel)
                assets.append({
                    "source_id": "asset:" + rel,
                    "source_refs": ["asset:" + rel],
                    "path": rel,
                    "kind": apath.suffix.lower().lstrip("."),
                    "bytes": apath.stat().st_size,
                    "modified_date": datetime.date.fromtimestamp(apath.stat().st_mtime).isoformat(),
                })

    for relative, entry in discovered:
        if args.subpath:
            sub = normalize_path(args.subpath).rstrip("/")
            if relative != sub and not relative.startswith(sub + "/"):
                continue
        suffix = entry.suffix.lower()
        mtime = datetime.date.fromtimestamp(entry.stat().st_mtime).isoformat()

        if suffix in ASSET_EXTS:
            if relative not in seen_asset_paths and len(assets) < budget_cfg["assets"]:
                seen_asset_paths.add(relative)
                assets.append({
                    "source_id": "asset:" + relative,
                    "source_refs": ["asset:" + relative],
                    "path": relative,
                    "kind": suffix.lstrip("."),
                    "bytes": entry.stat().st_size,
                    "modified_date": mtime,
                })
            continue

        if is_chat_candidate(relative):
            if relative not in seen_chat_paths and len(chats) < budget_cfg["chats"]:
                seen_chat_paths.add(relative)
                topics, excerpt, lc = extract_chat_summary(entry, budget_cfg["excerpt"], redact=strict_privacy)
                chats.append({
                    "source_id": "chat:" + relative,
                    "source_refs": ["chat:" + relative],
                    "path": relative,
                    "topics": topics,
                    "excerpt": excerpt,
                    "line_count": lc,
                    "modified_date": mtime,
                })
            continue

        if is_log_candidate(relative):
            if relative not in seen_log_paths and len(logs) < budget_cfg["logs"]:
                seen_log_paths.add(relative)
                summary, lc = extract_log_summary(entry, budget_cfg["excerpt"], redact=strict_privacy)
                logs.append({
                    "source_id": "log:" + relative,
                    "source_refs": ["log:" + relative],
                    "path": relative,
                    "summary": summary,
                    "line_count": lc,
                    "modified_date": mtime,
                })
            continue

        if suffix in DOC_EXTS and relative not in doc_by_path:
            if len(doc_by_path) + len(extra_docs) < budget_cfg["docs"]:
                headings, excerpt, lc, ls, le = extract_doc_context(entry, budget_cfg["excerpt"], redact=strict_privacy)
                extra_docs.append({
                    "source_id": "doc:" + relative,
                    "source_refs": ["doc:" + relative],
                    "path": relative,
                    "role": "user_selected_material" if not git_data else "workspace_document",
                    "doc_kind": classify_document_kind(relative),
                    "headings": headings,
                    "excerpt": excerpt,
                    "line_count": lc,
                    "excerpt_line_start": ls,
                    "excerpt_line_end": le,
                    "modified_date": mtime,
                })

    discovered_local_chats = []
    want_local_discover = bool(getattr(args, "discover_local_chats", False) or getattr(args, "include_local_chats", False) or getattr(args, "chat_dir", None))
    if want_local_discover:
        local_entries = discover_sessions(
            root,
            home_dir=getattr(args, "agent_home", None),
            chat_dirs=getattr(args, "chat_dir", None),
            max_sessions=budget_cfg["chats"],
        )
        discovered_local_chats = format_public_discovery_list(local_entries, strict_privacy=strict_privacy)
        if getattr(args, "include_local_chats", False) or getattr(args, "chat_dir", None):
            # If user only passed --chat-dir without --include-local-chats, only extract explicit chat_dir entries
            extract_entries = (
                local_entries
                if getattr(args, "include_local_chats", False)
                else [item for item in local_entries if item["match_basis"] == "explicit_chat_dir"]
            )
            for item in extract_chat_sources(extract_entries, max_chars=budget_cfg["excerpt"], strict_privacy=strict_privacy):
                if item["path"] not in seen_chat_paths and len(chats) < budget_cfg["chats"]:
                    seen_chat_paths.add(item["path"])
                    chats.append(item)

    all_docs = list(doc_by_path.values()) + extra_docs
    modules = build_modules(events, all_docs, chats, logs, assets)

    total_excl_sensitive = walk_excl_sensitive + (git_data["scan_meta"].get("excluded_sensitive_count", 0) if git_data else 0)
    total_excl_runtime = walk_excl_runtime + (git_data["scan_meta"].get("excluded_runtime_count", 0) if git_data else 0)
    if walk_excl_sensitive and "sensitive paths were skipped" not in warnings:
        warnings.append("sensitive paths were skipped")
    if walk_excl_runtime and "agent runtime paths were skipped" not in warnings:
        warnings.append("agent runtime paths were skipped")

    git_meta = git_data["scan_meta"] if git_data else {}
    git_stats = git_data["observed_stats"] if git_data else {}

    result = {
        "schema_version": 2,
        "scan_meta": {
            "source_mode": "workspace_git" if git_data else "workspace_documents",
            "repo": "<workspace>" if strict_privacy else str(root),
            "workspace": "<workspace>" if strict_privacy else str(root),
            "has_git": bool(git_data),
            "privacy_mode": privacy_mode,
            "budget": args.budget,
            "time_range": {"since": args.since, "until": args.until},
            "subpath": redact_sensitive_text(args.subpath) if strict_privacy and args.subpath else args.subpath,
            "author_filter": git_meta.get("author_filter", []),
            "repo_top_authors": git_meta.get("repo_top_authors", []),
            "release_markers": git_meta.get("release_markers", []),
            "excluded_sensitive_count": total_excl_sensitive,
            "excluded_runtime_count": total_excl_runtime,
            "discovered_local_chats_count": len(discovered_local_chats),
            "discovered_local_chats": discovered_local_chats,
            "local_chats_included": bool(getattr(args, "include_local_chats", False)),
            "warnings": warnings,
            "duration_ms": int((time.perf_counter() - started) * 1000),
        },
        "observed_stats": {
            "commits_scanned": git_stats.get("commits_scanned", 0),
            "files_touched": git_stats.get("files_touched", 0),
            "active_weeks": git_stats.get("active_weeks", 0),
            "candidate_events_total": git_stats.get("candidate_events_total", len(events)),
            "candidate_events_returned": len(events),
            "candidate_events_omitted": git_stats.get("candidate_events_omitted", 0),
            "documents_scanned": len(all_docs),
            "chats_scanned": len(chats),
            "logs_scanned": len(logs),
            "assets_scanned": len(assets),
            "modules_grouped": len(modules),
        },
        "modules": modules,
        "candidate_events": events,
        "document_sources": all_docs,
        "chat_sources": chats,
        "log_sources": logs,
        "asset_sources": assets,
    }
    return result


def build_parser():
    parser = argparse.ArgumentParser(
        description="Unified read-only workspace scanner grouping Git, docs, chats, logs, and assets by module"
    )
    parser.add_argument("--workspace", required=True, help="Project directory root (Git or non-Git)")
    parser.add_argument("--author", action="append", help="Filter Git author(s), repeatable")
    parser.add_argument("--since", help="Start date YYYY-MM-DD")
    parser.add_argument("--until", help="End date YYYY-MM-DD")
    parser.add_argument("--subpath", help="Optional relative subpath inside workspace")
    parser.add_argument("--doc", action="append", help="Additional relative document path inside Git repo")
    parser.add_argument("--chat", action="append", help="Explicit exported Agent chat log file (md/txt/json/jsonl)")
    parser.add_argument("--chat-dir", action="append", help="Explicit directory of exported Agent chat logs")
    parser.add_argument("--discover-local-chats", action="store_true",
                        help="List metadata of local Agent sessions matching this workspace without reading bodies")
    parser.add_argument("--include-local-chats", action="store_true",
                        help="Opt-in after user confirmation: extract redacted summaries from matched local Agent sessions")
    parser.add_argument("--agent-home", help="Optional override for user home directory when discovering local Agent sessions")
    parser.add_argument("--log", action="append", help="Explicit test or dev log file")
    parser.add_argument("--asset", action="append", help="Explicit screenshot or visual asset file")
    parser.add_argument("--budget", choices=sorted(WORKSPACE_BUDGETS), default="annual")
    parser.add_argument("--privacy", choices=("standard", "strict"), default="strict")
    parser.add_argument("--out-file", help="Write evidence JSON outside --workspace")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        result = scan_workspace(args)
        encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.out_file:
            out_path = Path(args.out_file).expanduser().resolve()
            root = Path(args.workspace).expanduser().resolve()
            try:
                out_path.relative_to(root)
            except ValueError:
                pass
            else:
                raise ScanError("--out-file must be outside --workspace to preserve read-only scanning")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(encoded.encode("utf-8"))
            summary = {
                "status": "ok",
                "out_file": "<out-file>" if args.privacy == "strict" else str(out_path),
                "privacy_mode": args.privacy,
                "modules_grouped": result["observed_stats"]["modules_grouped"],
                "commits_scanned": result["observed_stats"]["commits_scanned"],
                "documents_scanned": result["observed_stats"]["documents_scanned"],
                "chats_scanned": result["observed_stats"]["chats_scanned"],
                "logs_scanned": result["observed_stats"]["logs_scanned"],
                "assets_scanned": result["observed_stats"]["assets_scanned"],
                "warnings_count": len(result["scan_meta"]["warnings"]),
            }
            print(json.dumps(summary, ensure_ascii=False))
        else:
            print(encoded, end="")
        return 0
    except (ScanError, OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
