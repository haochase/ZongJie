#!/usr/bin/env python3
"""Interactive curation helper for zongjie module/feature summaries.

Allows users (or the host Agent on the user's behalf) to deterministically:
  - Render a human-readable, numbered Evidence Map summary grouped by module
  - Exclude out-of-scope modules or individual features (e.g., other teammates' work)
  - Merge or rename modules
  - Attach user-verified notes/metrics and lock a target writing style
  - Emit a clean curated outline JSON so excluded items never leak into Step 3
"""

import argparse
import json
import sys
from pathlib import Path


STYLE_PRESETS = {
    "executive": "管理述职风：结论先行、按业务/项目模块呈现成果与影响，克制专业、避免空泛套话",
    "technical": "技术复盘风：突出架构演进、技术取舍、工程稳定性、测试覆盖与遗留风险，细节可追溯",
    "business": "业务通俗风：少用底层技术黑话，把工程动作翻译成对业务交付、效率或体验的具体支撑",
    "ppt-outline": "汇报 PPT 大纲风：分页结构、每页核心观点 + 3 条要点 + 建议配图/数据位，便于直接转幻灯片",
    "oral-script": "答辩口播稿风：自然流畅、适合 3～5 分钟口头述职的衔接表达，附带应对追问的证据锚点",
}


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def normalize_plan(data):
    """Accept either raw scan_workspace.py output or an already-curated plan."""
    if "curation" in data and "modules" in data:
        return data
    return {
        "schema_version": 2,
        "scan_meta": data.get("scan_meta", {}),
        "observed_stats": data.get("observed_stats", {}),
        "modules": data.get("modules", []),
        "candidate_events": data.get("candidate_events", []),
        "document_sources": data.get("document_sources", []),
        "chat_sources": data.get("chat_sources", []),
        "log_sources": data.get("log_sources", []),
        "asset_sources": data.get("asset_sources", []),
        "curation": {
            "excluded_modules": [],
            "excluded_features": [],
            "merged_modules": [],
            "style": "executive",
            "custom_style": "",
            "audience": "",
            "confirmed": False,
        },
    }


def apply_curation(plan, args):
    curation = plan["curation"]
    modules = plan["modules"]

    if args.style:
        curation["style"] = args.style
    if args.custom_style:
        curation["custom_style"] = args.custom_style.strip()
    if args.audience:
        curation["audience"] = args.audience.strip()

    # Exclude entire modules
    for mod_id in (args.exclude_module or []):
        target_id = mod_id.strip().upper()
        for mod in modules:
            if mod["module_id"].upper() == target_id:
                mod["included"] = False
                for feat in mod.get("features", []):
                    feat["included"] = False
                if target_id not in curation["excluded_modules"]:
                    curation["excluded_modules"].append(target_id)

    # Exclude individual features
    for feat_id in (args.exclude_item or []):
        target_fid = feat_id.strip().upper()
        for mod in modules:
            for feat in mod.get("features", []):
                if feat["feature_id"].upper() == target_fid:
                    feat["included"] = False
                    if target_fid not in curation["excluded_features"]:
                        curation["excluded_features"].append(target_fid)

    # Filter out commits not matching kept author substring(s)
    if args.keep_author:
        needles = [v.strip().lower() for v in args.keep_author if v.strip()]
        for mod in modules:
            for feat in mod.get("features", []):
                author = str(feat.get("author") or "").lower()
                if feat.get("kind") == "git_commit" and author:
                    if not any(n in author for n in needles):
                        feat["included"] = False
                        if feat["feature_id"] not in curation["excluded_features"]:
                            curation["excluded_features"].append(feat["feature_id"])

    # Merge modules (e.g. --merge M1,M2=支付稳定性专项)
    for spec in (args.merge or []):
        if "=" not in spec:
            raise ValueError("--merge must use format M1,M2=NewModuleName")
        ids_part, new_name = spec.split("=", 1)
        merge_ids = [item.strip().upper() for item in ids_part.split(",") if item.strip()]
        if len(merge_ids) < 2:
            raise ValueError("--merge requires at least two module IDs")
        matched = [m for m in modules if m["module_id"].upper() in merge_ids]
        if len(matched) < 2:
            raise ValueError(f"Could not find all modules to merge: {merge_ids}")
        primary = matched[0]
        primary["name"] = new_name.strip() or primary["name"]
        primary["included"] = True
        for extra in matched[1:]:
            primary["features"].extend(extra.get("features", []))
            primary["authors"] = sorted(set(primary.get("authors", [])) | set(extra.get("authors", [])))
            for rkind in ("docs", "chats", "logs", "assets"):
                merged_res = list(dict.fromkeys(
                    primary.get("evidence_resources", {}).get(rkind, [])
                    + extra.get("evidence_resources", {}).get(rkind, [])
                ))
                primary.setdefault("evidence_resources", {})[rkind] = merged_res
            primary["user_notes"].extend(extra.get("user_notes", []))
            extra["included"] = False
            extra["merged_into"] = primary["module_id"]
        curation["merged_modules"].append({"sources": merge_ids, "into": primary["module_id"], "name": primary["name"]})

    # Rename module (e.g. --rename M1=认证与限流核心模块)
    for spec in (args.rename or []):
        if "=" not in spec:
            raise ValueError("--rename must use format M1=NewModuleName")
        mid, new_name = spec.split("=", 1)
        for mod in modules:
            if mod["module_id"].upper() == mid.strip().upper():
                mod["name"] = new_name.strip()

    # Add user-verified outcome note to a module (e.g. --add-note M1=线上超时告警下降35%)
    for spec in (args.add_note or []):
        if "=" not in spec:
            raise ValueError("--add-note must use format M1=Your verified note")
        mid, note = spec.split("=", 1)
        for mod in modules:
            if mod["module_id"].upper() == mid.strip().upper():
                mod.setdefault("user_notes", []).append(note.strip())

    # Auto-hide modules where every feature was excluded and no notes/resources remain active
    for mod in modules:
        if mod.get("features") and not any(f.get("included", True) for f in mod["features"]):
            mod["included"] = False

    if args.confirm:
        curation["confirmed"] = True

    return plan


def prune_for_final_report(plan):
    """Return a clean copy containing ONLY included modules and features."""
    included_modules = []
    kept_source_ids = set()
    for mod in plan["modules"]:
        if not mod.get("included", True):
            continue
        kept_features = [f for f in mod.get("features", []) if f.get("included", True)]
        for f in kept_features:
            kept_source_ids.add(f["source_id"])
        for rkind in ("docs", "chats", "logs", "assets"):
            for sid in mod.get("evidence_resources", {}).get(rkind, []):
                kept_source_ids.add(sid)
        clean_mod = dict(mod)
        clean_mod["features"] = kept_features
        included_modules.append(clean_mod)

    return {
        "schema_version": plan.get("schema_version", 2),
        "scan_meta": plan.get("scan_meta", {}),
        "observed_stats": plan.get("observed_stats", {}),
        "curation": plan.get("curation", {}),
        "modules": included_modules,
        "candidate_events": [e for e in plan.get("candidate_events", []) if e.get("source_id") in kept_source_ids],
        "document_sources": [d for d in plan.get("document_sources", []) if d.get("source_id") in kept_source_ids],
        "chat_sources": [c for c in plan.get("chat_sources", []) if c.get("source_id") in kept_source_ids],
        "log_sources": [l for l in plan.get("log_sources", []) if l.get("source_id") in kept_source_ids],
        "asset_sources": [a for a in plan.get("asset_sources", []) if a.get("source_id") in kept_source_ids],
    }


def render_summary_markdown(plan):
    meta = plan.get("scan_meta", {})
    stats = plan.get("observed_stats", {})
    curation = plan.get("curation", {})
    log_map = {item["source_id"]: item for item in plan.get("log_sources", [])}
    asset_map = {item["source_id"]: item for item in plan.get("asset_sources", [])}

    style_key = curation.get("style", "executive")
    style_desc = curation.get("custom_style") or STYLE_PRESETS.get(style_key, style_key)
    header_token = "EVIDENCE_REVIEW_REQUIRED" if not curation.get("confirmed") else "CURATED_OUTLINE_CONFIRMED"

    lines = [
        header_token,
        "",
        "## 扫描与整理范围",
        f"- 工作区：`{meta.get('workspace', '<workspace>')}`（隐私模式：`{meta.get('privacy_mode', 'strict')}`）",
        f"- 时间范围：`{meta.get('time_range', {}).get('since') or '未限定'} ~ {meta.get('time_range', {}).get('until') or '未限定'}`",
        f"- 发现痕迹：提交 {stats.get('commits_scanned', 0)} 条 · 文档 {stats.get('documents_scanned', 0)} 份 · 聊天记录 {stats.get('chats_scanned', 0)} 份 · 测试/开发日志 {stats.get('logs_scanned', 0)} 份 · 截图/素材 {stats.get('assets_scanned', 0)} 份",
        f"- 目标文风：`{style_key}` — {style_desc}",
    ]
    if curation.get("audience"):
        lines.append(f"- 目标读者：{curation['audience']}")
    if meta.get("warnings"):
        lines.append("- 扫描提醒：" + "；".join(str(w) for w in meta["warnings"]))
    lines.append("")

    active_mods = [m for m in plan["modules"] if m.get("included", True)]
    excluded_mods = [m for m in plan["modules"] if not m.get("included", True)]

    lines.append("## 分模块工作摘要（支持按编号微操）")
    lines.append("")
    if not active_mods:
        lines.append("（当前没有保留的模块，请调整筛选条件。）")
        lines.append("")
    for mod in active_mods:
        authors_str = "、".join(mod.get("authors", [])) or "文档/非 Git 来源"
        span = mod.get("time_span")
        span_str = f"{span['start']} ~ {span['end']}" if span else "无提交时间窗"
        lines.append(f"### [{mod['module_id']}] {mod['name']}（{span_str}｜涉及作者：{authors_str}）")
        kept_features = [f for f in mod.get("features", []) if f.get("included", True)]
        if kept_features:
            for feat in kept_features:
                author_note = f"（{feat['author']}）" if feat.get("author") else ""
                lines.append(f"- `{feat['feature_id']}` {feat['title']} {author_note} `[[{feat['source_id']}]]`")
        else:
            lines.append("- （该模块当前仅包含辅助资源，无独立功能条目）")

        res = mod.get("evidence_resources", {})
        if res.get("logs"):
            log_desc = []
            for sid in res["logs"]:
                item = log_map.get(sid, {})
                brief = item.get("summary", "")[:90]
                log_desc.append(f"`[[{sid}]]`（{brief or '测试/开发日志'}）")
            lines.append("- **关联测试/开发日志**：" + "；".join(log_desc))
        if res.get("assets"):
            asset_desc = []
            for sid in res["assets"]:
                item = asset_map.get(sid, {})
                asset_desc.append(f"`[[{sid}]]`（{item.get('kind', 'asset')}）")
            lines.append("- **可附截图/视觉素材**：" + "、".join(asset_desc))
        if mod.get("user_notes"):
            for note in mod["user_notes"]:
                lines.append(f"- **已确认业务/补充说明**：{note}")
        lines.append("")

    if excluded_mods or curation.get("excluded_features"):
        lines.append("## 已排除项（不会进入最终汇报）")
        if excluded_mods:
            lines.append("- 已排除模块：" + "、".join(f"`{m['module_id']}` {m['name']}" for m in excluded_mods))
        if curation.get("excluded_features"):
            lines.append("- 已排除功能点：" + "、".join(f"`{fid}`" for fid in curation["excluded_features"]))
        lines.append("")

    if not curation.get("confirmed"):
        lines.extend([
            "## 下一步微操提示（你可以直接用自然语言告诉我）",
            "- **排除非本人或不适合汇报的内容**：例如「排除 M3」「删掉 M1-F2」「只保留作者为 Zhang 的提交」",
            "- **调整模块结构**：例如「把 M1 和 M2 合并成『核心交易稳定性』」「把 M1 改名为『登录重构』」",
            "- **补充真实结果与定文风**：例如「M1 补充说明：上线后超时告警下降 35%」「按管理述职风 / PPT 大纲风生成完整年终汇报」",
            "- **直接确认生成**：回复「确认以上内容，生成完整汇报稿件」即可进入最终写作。",
            "",
        ])
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Render and curate a zongjie module/feature summary before generating the final report"
    )
    parser.add_argument("--input", required=True, help="Input evidence JSON from scan_workspace.py or prior curation plan")
    parser.add_argument("--exclude-module", action="append", help="Module ID to exclude (e.g. M3), repeatable")
    parser.add_argument("--exclude-item", action="append", help="Feature ID to exclude (e.g. M1-F2), repeatable")
    parser.add_argument("--keep-author", action="append", help="Keep only Git commits matching author substring")
    parser.add_argument("--merge", action="append", help="Merge modules: M1,M2=Merged Module Name")
    parser.add_argument("--rename", action="append", help="Rename module: M1=New Name")
    parser.add_argument("--add-note", action="append", help="Add user-verified note: M1=Verified outcome")
    parser.add_argument("--style", choices=sorted(STYLE_PRESETS), help="Target report writing style preset")
    parser.add_argument("--custom-style", help="Free-form user writing style requirement")
    parser.add_argument("--audience", help="Target report reader/audience")
    parser.add_argument("--confirm", action="store_true", help="Lock curated outline and prune excluded items")
    parser.add_argument("--plan-out", help="Write updated curated plan JSON to this path")
    parser.add_argument("--markdown-out", help="Optional path to write rendered Markdown summary")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        raw = load_json(args.input)
        plan = normalize_plan(raw)
        plan = apply_curation(plan, args)
        output_plan = prune_for_final_report(plan) if args.confirm else plan
        if args.plan_out:
            out_path = Path(args.plan_out).expanduser().resolve()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(output_plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        markdown = render_summary_markdown(plan)
        if args.markdown_out:
            md_path = Path(args.markdown_out).expanduser().resolve()
            md_path.parent.mkdir(parents=True, exist_ok=True)
            md_path.write_text(markdown, encoding="utf-8")
        print(markdown, end="")
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
