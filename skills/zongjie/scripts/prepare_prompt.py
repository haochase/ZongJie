#!/usr/bin/env python3
"""Prepare a privacy-aware prompt packet for any Agent Skills-compatible host."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
SCANNER = SCRIPT_DIR / "scan_git_repo.py"
DOCUMENT_SCANNER = SCRIPT_DIR / "scan_documents.py"
WORKSPACE_SCANNER = SCRIPT_DIR / "scan_workspace.py"
STYLE_GUIDE = SKILL_DIR / "references" / "style-guide.md"
MODE_FILES = {
    "annual-report": SKILL_DIR / "references" / "modes" / "annual-report.md",
    "weekly": SKILL_DIR / "references" / "modes" / "weekly.md",
    "retrospective": SKILL_DIR / "references" / "modes" / "retrospective.md",
    "portfolio": SKILL_DIR / "references" / "modes" / "portfolio.md",
    "share": SKILL_DIR / "references" / "modes" / "share.md",
}


def build_parser():
    parser = argparse.ArgumentParser(
        description="Prepare a source-linked prompt packet for an AI Agent"
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--workspace", help="Project directory root (auto-scans Git, docs, chats, logs, assets)")
    source.add_argument("--repo", help="Git work-tree root")
    source.add_argument("--root", help="Directory containing Markdown/TXT materials")
    source.add_argument("--file", action="append", dest="files",
                        help="Markdown/TXT material to scan, repeatable")
    parser.add_argument("--mode", choices=sorted(MODE_FILES), default="weekly")
    parser.add_argument("--author", action="append")
    parser.add_argument("--since")
    parser.add_argument("--until")
    parser.add_argument("--subpath")
    parser.add_argument("--doc", action="append")
    parser.add_argument("--chat", action="append")
    parser.add_argument("--chat-dir", action="append")
    parser.add_argument("--include-local-chats", action="store_true")
    parser.add_argument("--agent-home")
    parser.add_argument("--log", action="append")
    parser.add_argument("--asset", action="append")
    parser.add_argument("--pattern", default="**/*.md",
                        help="Document glob used with --root")
    parser.add_argument("--budget", choices=("compact", "standard", "detailed", "annual"), default="standard")
    parser.add_argument("--privacy", choices=("standard", "strict"), default="strict")
    parser.add_argument("--style", default="", help="Preferred writing style preset or description")
    parser.add_argument("--out-file", help="Write the prompt outside the repository")
    return parser


def scan_inputs(args):
    if args.mode == "share":
        raise ValueError(
            "share mode requires an existing shareable_public checkpoint; "
            "use render_share_card.py after reviewing that checkpoint"
        )
    if args.workspace:
        budget = "annual" if (args.mode == "annual-report" and args.budget == "standard") else args.budget
        command = [
            sys.executable, str(WORKSPACE_SCANNER), "--workspace", args.workspace,
            "--budget", budget, "--privacy", args.privacy,
        ]
        for option, values in (
            ("--author", args.author),
            ("--doc", args.doc),
            ("--chat", args.chat),
            ("--chat-dir", args.chat_dir),
            ("--log", args.log),
            ("--asset", args.asset),
        ):
            for value in values or []:
                command.extend([option, value])
        if args.include_local_chats:
            command.append("--include-local-chats")
        if args.agent_home:
            command.extend(["--agent-home", args.agent_home])
        for option, value in (("--since", args.since), ("--until", args.until), ("--subpath", args.subpath)):
            if value:
                command.extend([option, value])
    elif args.repo:
        budget = "detailed" if args.budget == "annual" else args.budget
        command = [
            sys.executable, str(SCANNER), "--repo", args.repo,
            "--budget", budget, "--privacy", args.privacy,
        ]
        for option, values in (("--author", args.author), ("--doc", args.doc)):
            for value in values or []:
                command.extend([option, value])
        for option, value in (("--since", args.since), ("--until", args.until), ("--subpath", args.subpath)):
            if value:
                command.extend([option, value])
    else:
        budget = "detailed" if args.budget == "annual" else args.budget
        command = [
            sys.executable, str(DOCUMENT_SCANNER),
            "--budget", budget, "--privacy", args.privacy,
        ]
        if args.root:
            command.extend(["--root", args.root, "--pattern", args.pattern])
        else:
            for value in args.files or []:
                command.extend(["--file", value])
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise ValueError(result.stdout.strip() or result.stderr.strip() or "scan failed")
    return json.loads(result.stdout)


def format_sources(data):
    lines = []
    modules = data.get("modules", [])
    if modules:
        lines.append("## 分模块候选工作摘要（可供用户微操筛选）")
        lines.append("")
        for mod in modules:
            authors = "、".join(mod.get("authors", [])) or "非 Git/文档来源"
            lines.append(f"### [{mod['module_id']}] {mod['name']}（作者：{authors}）")
            for feat in mod.get("features", [])[:12]:
                lines.append(f"- `{feat['feature_id']}` {feat['title']} `[[{feat['source_id']}]]`")
            res = mod.get("evidence_resources", {})
            if res.get("logs"):
                lines.append("- 关联测试/开发日志：" + "、".join(f"`[[{sid}]]`" for sid in res["logs"]))
            if res.get("assets"):
                lines.append("- 可附截图/视觉素材：" + "、".join(f"`[[{sid}]]`" for sid in res["assets"]))
            lines.append("")

    events = data.get("candidate_events", [])
    documents = data.get("document_sources", [])
    chats = data.get("chat_sources", [])
    logs = data.get("log_sources", [])
    assets = data.get("asset_sources", [])

    if events and not modules:
        lines.append("## 可核对的工作痕迹")
        lines.append("")
        for event in events:
            source = event.get("source_id", "event:unknown")
            title = event.get("title", "")
            date = event.get("date", "")
            paths = ", ".join(event.get("touched_paths_sample", [])[:8])
            lines.append(f"- `{source}` {date} {title}，涉及：{paths or '路径未提供'}")
        lines.append("")
    if documents:
        lines.append("## 文档来源")
        lines.append("")
        for document in documents:
            source = document.get("source_id", "doc:unknown")
            role = document.get("doc_kind") or document.get("role", "unknown")
            excerpt = document.get("excerpt", "").strip()
            lines.append(f"- `{source}`（{role}）：{excerpt}")
        lines.append("")
    if chats:
        lines.append("## Agent 协作聊天记录来源（已脱敏摘录）")
        lines.append("")
        for chat in chats:
            lines.append(f"- `{chat['source_id']}`：{chat.get('excerpt', '')}")
        lines.append("")
    if logs:
        lines.append("## 开发与测试日志来源")
        lines.append("")
        for log in logs:
            lines.append(f"- `{log['source_id']}`：{log.get('summary', '')}")
        lines.append("")
    if assets:
        lines.append("## 截图与视觉证据资源")
        lines.append("")
        for asset in assets:
            lines.append(f"- `{asset['source_id']}`（{asset.get('kind', 'asset')}，{asset.get('bytes', 0)} bytes）")
        lines.append("")
    return lines


def format_author_filter(values):
    values = list(dict.fromkeys(values or []))
    if len(values) == 2 and values[1] == "<redacted>" and "<" not in values[0]:
        return values[0] + " <redacted>"
    return ", ".join(values) or "not specified"


def format_boundaries(meta, stats):
    warnings = meta.get("warnings", [])
    excluded_sensitive = meta.get("excluded_sensitive_count", 0)
    excluded_runtime = meta.get("excluded_runtime_count", 0)
    omitted = stats.get("candidate_events_omitted", 0)
    lines = ["## 证据边界", ""]
    lines.append("- 只把下方列出的来源交给 Agent，未列出的文件和对话不在本次证据范围内。")
    if omitted:
        lines.append(
            f"- 候选提交共 {stats.get('candidate_events_total', 0)} 条，本包返回 "
            f"{stats.get('candidate_events_returned', 0)} 条，另有 {omitted} 条因预算未列出。"
        )
    if excluded_sensitive:
        lines.append(f"- 已排除 {excluded_sensitive} 个敏感路径或材料。")
    if excluded_runtime:
        lines.append(f"- 已排除 {excluded_runtime} 个 Agent 运行目录路径。")
    if warnings:
        lines.append("- 扫描警告：" + "；".join(str(item) for item in warnings))
    if not (omitted or excluded_sensitive or excluded_runtime or warnings):
        lines.append("- 扫描器未报告额外排除项或警告。")
    lines.append("")
    return lines


def render_prompt(data, mode, style=""):
    meta = data.get("scan_meta", {})
    stats = data.get("observed_stats", {})
    contract = MODE_FILES[mode].read_text(encoding="utf-8")
    source_mode = meta.get("source_mode", "git")
    if source_mode == "documents":
        source_label = "Markdown/TXT 文档"
        scope_lines = [
            f"- source: {source_label}",
            f"- root: {meta.get('root') or 'selected files'}",
            f"- files requested: {stats.get('files_requested', 0)}",
            f"- files returned: {stats.get('files_returned', 0)}",
        ]
    elif source_mode.startswith("workspace_"):
        source_label = "工程目录全痕迹（Git + 文档 + 聊天导出 + 测试日志 + 截图素材）" if meta.get("has_git") else "工程目录文档与工程痕迹（无 Git）"
        scope_lines = [
            f"- source: {source_label}",
            f"- workspace: {meta.get('workspace', '<workspace>')}",
            f"- time: {meta.get('time_range', {}).get('since') or 'unspecified'} ~ {meta.get('time_range', {}).get('until') or 'unspecified'}",
            f"- modules grouped: {stats.get('modules_grouped', 0)}",
            f"- commits: {stats.get('commits_scanned', 0)}, docs: {stats.get('documents_scanned', 0)}, chats: {stats.get('chats_scanned', 0)}, logs: {stats.get('logs_scanned', 0)}, assets: {stats.get('assets_scanned', 0)}",
        ]
    else:
        source_label = "Git 仓库"
        scope_lines = [
            f"- source: {source_label}",
            f"- repo: {meta.get('repo', '<repo>')}",
            f"- time: {meta.get('time_range', {}).get('since') or 'unspecified'} ~ {meta.get('time_range', {}).get('until') or 'unspecified'}",
            f"- subpath: {meta.get('subpath') or 'all selected paths'}",
            f"- author: {format_author_filter(meta.get('author_filter', []))}",
            f"- commits scanned: {stats.get('commits_scanned', 0)}",
            f"- files touched: {stats.get('files_touched', 0)}",
        ]
    lines = [
        "# zongjie Agent 工作包",
        "",
        f"模式：`{mode}`",
        "隐私模式：`%s`" % meta.get("privacy_mode", "standard"),
    ]
    if style:
        lines.append(f"指定文风：{style}")
    lines.extend([
        "",
        "你正在处理一份由 zongjie 准备的本地证据包。只使用下面列出的来源，不要声称读取了其他文件。",
        "第一行必须输出精确 token `EVIDENCE_REVIEW_REQUIRED`。先展示分模块摘要与两栏 Evidence Map，允许用户排除非本人模块/功能点、补充业务指标或调整文风，等待用户确认后才生成最终稿件。",
        "没有来源支持的数字、性能、业务收益、用户效果和个人归因必须标记为待确认。",
        "",
        "## 扫描范围",
        "",
    ])
    lines.extend(scope_lines)
    lines.extend([""])
    lines.extend(format_boundaries(meta, stats))
    lines.extend(format_sources(data))
    lines.extend([
        "## 用户下一步",
        "",
        "请先让用户微操筛选要保留的模块和功能点，用户确认后，按下面的模式契约与文风要求生成完整草稿：",
        "",
        contract.strip(),
        "",
        "## 输出要求",
        "",
        "- 保留 `[[event:<commit-sha>]]`、`[[doc:<relative-path>]]`、`[[chat:<relative-path>]]`、`[[log:<relative-path>]]`、`[[asset:<relative-path>]]` 来源引用。",
        "- 已被用户排除的模块和功能点严禁出现在最终稿件中。",
        "- 不要把提交数、文件数或扫描数量写成业务成果。",
        "- 如果证据不足，明确写出缺口和需要补充的数据。",
    ])
    return "\n".join(lines).rstrip() + "\n"


def write_output(text, output, roots):
    if not output:
        print(text, end="")
        return
    target = Path(output).expanduser().resolve()
    for root in roots:
        root = Path(root).expanduser().resolve()
        boundary = root if root.is_dir() else root.parent
        try:
            target.relative_to(boundary)
        except ValueError:
            continue
        raise ValueError("--out-file must be outside the selected source")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(json.dumps({"status": "written", "path": str(target), "mode": "prompt"}, ensure_ascii=False))


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        data = scan_inputs(args)
        if args.workspace:
            roots = [args.workspace]
        elif args.repo:
            roots = [args.repo]
        elif args.root:
            roots = [args.root]
        else:
            roots = args.files or []
        write_output(render_prompt(data, args.mode, style=args.style), args.out_file, roots)
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
