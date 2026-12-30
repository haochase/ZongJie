#!/usr/bin/env python3
"""Opt-in, project-scoped local Agent session discovery and safe summarization.

Privacy & safety contract:
  1. Never reads sessions belonging to unrelated projects: strictly matches
     the target workspace path (normalized across Windows/POSIX and Claude
     Code's slug encoding).
  2. Supports a metadata-only discovery phase (--list-only, default) that
     never reads or emits conversation bodies until the user explicitly opts in.
  3. On explicit import (--extract), extracts ONLY high-level user task topics
     and brief assistant conclusions (never full raw logs, never tool output
     dumps), with strict content redaction enabled by default.
  4. Uses Python 3.8+ standard library only; read-only, zero network calls.
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

from scan_git_repo import extract_doc_context, redact_sensitive_text, sensitive_path


MAX_HEADER_LINES = 25
MAX_SCAN_LINES = 300
MAX_SESSIONS_PER_AGENT = 50


def normalize_match_path(value):
    if not value:
        return ""
    text = str(value).strip().replace("\\", "/").rstrip("/")
    # Normalize Windows drive letter casing (E:/foo == e:/foo)
    if len(text) >= 2 and text[1] == ":":
        text = text[0].lower() + text[1:]
    return text


def path_matches_workspace(candidate_cwd, workspace_norm):
    cand = normalize_match_path(candidate_cwd)
    if not cand or not workspace_norm:
        return False
    return cand == workspace_norm or cand.startswith(workspace_norm + "/")


def claude_project_slug(workspace_path):
    """Reproduce Claude Code's project directory slug (e.g. E:\\work\\app -> e--work-app)."""
    raw = str(Path(workspace_path).resolve())
    slug = re.sub(r"[^A-Za-z0-9]", "-", raw)
    return slug.lower().strip("-")


def _extract_text_from_content(content):
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                # Skip tool_use / tool_result blocks so we never dump raw file/command output
                block_type = str(item.get("type") or "").lower()
                if block_type in {"tool_use", "tool_result", "function_call", "function_call_output", "thinking"}:
                    continue
                txt = item.get("text") or item.get("input_text") or item.get("output_text") or ""
                if isinstance(txt, str) and txt.strip():
                    parts.append(txt.strip())
            elif isinstance(item, str) and item.strip():
                parts.append(item.strip())
        return " ".join(parts).strip()
    return ""


def _inspect_codex_cwd(jsonl_path):
    try:
        with jsonl_path.open("r", encoding="utf-8-sig", errors="replace") as handle:
            for idx, raw_line in enumerate(handle):
                if idx >= MAX_HEADER_LINES:
                    break
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(obj, dict):
                    continue
                for key in ("cwd", "workspace", "workdir", "project_path"):
                    if obj.get(key):
                        return str(obj[key])
                payload = obj.get("payload")
                if isinstance(payload, dict):
                    for key in ("cwd", "workspace", "workdir", "project_path"):
                        if payload.get(key):
                            return str(payload[key])
    except OSError:
        return ""
    return ""


def _inspect_claude_cwd(jsonl_path):
    try:
        with jsonl_path.open("r", encoding="utf-8-sig", errors="replace") as handle:
            for idx, raw_line in enumerate(handle):
                if idx >= MAX_HEADER_LINES:
                    break
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(obj, dict) and obj.get("cwd"):
                    return str(obj["cwd"])
    except OSError:
        return ""
    return ""


def _inspect_opencode_cwd(file_path):
    try:
        raw = file_path.read_text(encoding="utf-8-sig", errors="replace")[:8192]
    except OSError:
        return ""
    if file_path.suffix.lower() == ".jsonl":
        for line in raw.splitlines()[:MAX_HEADER_LINES]:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                for key in ("directory", "cwd", "projectPath", "workspace"):
                    if obj.get(key):
                        return str(obj[key])
    else:
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            return ""
        if isinstance(obj, dict):
            for key in ("directory", "cwd", "projectPath", "workspace"):
                if obj.get(key):
                    return str(obj[key])
            info = obj.get("info")
            if isinstance(info, dict):
                for key in ("directory", "cwd", "projectPath"):
                    if info.get(key):
                        return str(info[key])
    return ""


def discover_sessions(workspace, home_dir=None, chat_dirs=None, max_sessions=20):
    """Discover local Agent session files strictly scoped to `workspace` (metadata only)."""
    ws_path = Path(workspace).expanduser().resolve()
    ws_norm = normalize_match_path(ws_path)
    ws_slug = claude_project_slug(ws_path)
    home = Path(home_dir).expanduser().resolve() if home_dir else Path.home().resolve()

    candidates = []
    seen = set()

    def _add(agent, file_path, match_basis):
        resolved = file_path.resolve()
        if resolved in seen or sensitive_path(resolved.name):
            return
        seen.add(resolved)
        try:
            stat = resolved.stat()
        except OSError:
            return
        candidates.append({
            "agent": agent,
            "path": resolved,
            "filename": resolved.name,
            "match_basis": match_basis,
            "bytes": stat.st_size,
            "modified_date": datetime.date.fromtimestamp(stat.st_mtime).isoformat(),
            "mtime": stat.st_mtime,
        })

    # 1. Claude Code: <home>/.claude/projects/<slug>/*.jsonl
    claude_projects = home / ".claude" / "projects"
    if claude_projects.is_dir():
        try:
            project_dirs = sorted(claude_projects.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            project_dirs = []
        for proj_dir in project_dirs:
            if not proj_dir.is_dir():
                continue
            slug_matches = proj_dir.name.lower().strip("-") == ws_slug
            for session_file in sorted(proj_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:MAX_SESSIONS_PER_AGENT]:
                cwd = _inspect_claude_cwd(session_file)
                if cwd:
                    if path_matches_workspace(cwd, ws_norm):
                        _add("claude-code", session_file, "cwd_match")
                elif slug_matches:
                    _add("claude-code", session_file, "slug_match")

    # 2. Codex CLI: <home>/.codex/sessions/**/*.jsonl
    codex_sessions = home / ".codex" / "sessions"
    if codex_sessions.is_dir():
        try:
            codex_files = sorted(
                codex_sessions.rglob("*.jsonl"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )[:MAX_SESSIONS_PER_AGENT * 4]
        except OSError:
            codex_files = []
        for session_file in codex_files:
            cwd = _inspect_codex_cwd(session_file)
            if cwd and path_matches_workspace(cwd, ws_norm):
                _add("codex", session_file, "cwd_match")

    # 3. OpenCode: <home>/.local/share/opencode/storage/session/**/*.json* or <home>/.opencode/sessions/*
    for opencode_dir in (
        home / ".local" / "share" / "opencode" / "storage" / "session",
        home / ".opencode" / "sessions",
    ):
        if not opencode_dir.is_dir():
            continue
        try:
            oc_files = sorted(
                [p for p in opencode_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".json", ".jsonl"}],
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )[:MAX_SESSIONS_PER_AGENT * 2]
        except OSError:
            oc_files = []
        for session_file in oc_files:
            cwd = _inspect_opencode_cwd(session_file)
            if cwd and path_matches_workspace(cwd, ws_norm):
                _add("opencode", session_file, "cwd_match")

    # 4. User-specified custom chat export directories (--chat-dir)
    for raw_dir in (chat_dirs or []):
        cdir = Path(raw_dir).expanduser().resolve()
        if not cdir.is_dir():
            continue
        for item in sorted(cdir.rglob("*"), key=lambda p: p.stat().st_mtime if p.is_file() else 0, reverse=True):
            if item.is_file() and item.suffix.lower() in {".md", ".txt", ".json", ".jsonl"}:
                _add("custom-export", item, "explicit_chat_dir")

    candidates.sort(key=lambda item: (-item["mtime"], item["filename"].lower()))
    return candidates[:max_sessions]


def extract_session_digest(entry, max_chars=500, redact=True):
    """Safely extract ONLY high-level user task prompts and brief assistant conclusions."""
    file_path = entry["path"]
    suffix = file_path.suffix.lower()
    user_topics = []
    assistant_notes = []
    line_count = 0

    try:
        raw = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return [], "", 0

    lines = raw.splitlines()
    line_count = len(lines)

    if suffix == ".jsonl":
        for line in lines[:MAX_SCAN_LINES]:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue

            # Normalize Claude Code / Codex CLI / generic JSONL message envelopes
            role = str(obj.get("role") or obj.get("type") or "").lower()
            payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else None
            message = obj.get("message") if isinstance(obj.get("message"), dict) else None

            text = ""
            if message:
                role = str(message.get("role") or role).lower()
                text = _extract_text_from_content(message.get("content"))
            elif payload and payload.get("type") == "message":
                role = str(payload.get("role") or role).lower()
                text = _extract_text_from_content(payload.get("content"))
            elif payload and payload.get("type") in {"user_message", "agent_message"}:
                role = "user" if payload.get("type") == "user_message" else "assistant"
                text = _extract_text_from_content(payload.get("message") or payload.get("text") or payload.get("content"))
            else:
                text = _extract_text_from_content(obj.get("content") or obj.get("text") or obj.get("prompt"))

            if not text:
                continue
            first_line = text.splitlines()[0].strip()[:140]
            if not first_line:
                continue

            if role in {"user", "human"} and len(user_topics) < 6:
                if first_line not in user_topics:
                    user_topics.append(first_line)
            elif role in {"assistant", "agent", "model"} and len(assistant_notes) < 3:
                if first_line not in assistant_notes:
                    assistant_notes.append(first_line)
    elif suffix == ".json":
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict):
            for key in ("title", "summary", "goal"):
                if obj.get(key):
                    user_topics.append(str(obj[key]).strip()[:140])
            messages = obj.get("messages") or []
            if isinstance(messages, list):
                for msg in messages[:50]:
                    if not isinstance(msg, dict):
                        continue
                    role = str(msg.get("role") or "").lower()
                    txt = _extract_text_from_content(msg.get("content") or msg.get("text"))
                    if not txt:
                        continue
                    snippet = txt.splitlines()[0].strip()[:140]
                    if role in {"user", "human"} and len(user_topics) < 6:
                        user_topics.append(snippet)
                    elif role in {"assistant", "agent"} and len(assistant_notes) < 3:
                        assistant_notes.append(snippet)
        elif isinstance(obj, list):
            for msg in obj[:50]:
                if isinstance(msg, dict):
                    txt = _extract_text_from_content(msg.get("content") or msg.get("text") or msg.get("title"))
                    if txt and len(user_topics) < 6:
                        user_topics.append(txt.splitlines()[0].strip()[:140])
    else:
        headings, excerpt_md, _, _, _ = extract_doc_context(file_path, max_chars, redact=False)
        user_topics = headings[:6]
        if not user_topics and excerpt_md:
            user_topics = [excerpt_md.splitlines()[0][:140]]

    segments = []
    if user_topics:
        segments.append("任务主题：" + "；".join(user_topics[:5]))
    if assistant_notes:
        segments.append("阶段结论：" + "；".join(assistant_notes[:2]))
    excerpt = " | ".join(segments)
    if len(excerpt) > max_chars:
        excerpt = excerpt[:max_chars].rstrip() + "..."

    if redact:
        user_topics = [redact_sensitive_text(item) for item in user_topics]
        excerpt = redact_sensitive_text(excerpt)

    return user_topics, excerpt, line_count


def format_public_discovery_list(entries, strict_privacy=True):
    items = []
    for entry in entries:
        agent = entry["agent"]
        virtual_path = f"local/{agent}/{entry['filename']}"
        items.append({
            "agent": agent,
            "source_id": f"chat:{virtual_path}",
            "path": virtual_path if strict_privacy else str(entry["path"]),
            "filename": entry["filename"],
            "match_basis": entry["match_basis"],
            "modified_date": entry["modified_date"],
            "bytes": entry["bytes"],
        })
    return items


def extract_chat_sources(entries, max_chars=500, strict_privacy=True):
    sources = []
    seen_ids = set()
    for idx, entry in enumerate(entries, start=1):
        agent = entry["agent"]
        base_rel = f"local/{agent}/{entry['filename']}"
        rel = base_rel
        if f"chat:{rel}" in seen_ids:
            rel = f"local/{agent}/{idx}-{entry['filename']}"
        source_id = f"chat:{rel}"
        seen_ids.add(source_id)

        topics, excerpt, line_count = extract_session_digest(entry, max_chars=max_chars, redact=strict_privacy)
        if not excerpt and not topics:
            continue
        sources.append({
            "source_id": source_id,
            "source_refs": [source_id],
            "path": rel,
            "agent": agent,
            "match_basis": entry["match_basis"],
            "topics": topics,
            "excerpt": excerpt,
            "line_count": line_count,
            "modified_date": entry["modified_date"],
        })
    return sources


def build_parser():
    parser = argparse.ArgumentParser(
        description="Discover and optionally redact-summarize local Agent chat sessions belonging to a workspace"
    )
    parser.add_argument("--workspace", required=True, help="Target project directory root")
    parser.add_argument("--home-dir", help="Optional override for user home directory (for testing/custom layouts)")
    parser.add_argument("--chat-dir", action="append", help="Optional explicit directory of exported chat logs")
    parser.add_argument("--max-sessions", type=int, default=20)
    parser.add_argument("--extract", action="store_true",
                        help="Opt-in: extract strictly redacted task topics/summaries (default is metadata list-only)")
    parser.add_argument("--privacy", choices=("standard", "strict"), default="strict")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        strict = args.privacy == "strict"
        entries = discover_sessions(
            args.workspace,
            home_dir=args.home_dir,
            chat_dirs=args.chat_dir,
            max_sessions=args.max_sessions,
        )
        payload = {
            "status": "ok",
            "mode": "extract" if args.extract else "list_only",
            "privacy_mode": args.privacy,
            "workspace": "<workspace>" if strict else str(Path(args.workspace).expanduser().resolve()),
            "discovered_count": len(entries),
            "discovered_sessions": format_public_discovery_list(entries, strict_privacy=strict),
        }
        if args.extract:
            payload["chat_sources"] = extract_chat_sources(entries, strict_privacy=strict)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
