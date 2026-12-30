#!/usr/bin/env python3
"""Validate evidence references and claim coverage in a zongjie report."""

import argparse
import json
import re
import sys
from pathlib import Path


REFERENCE_PATTERN = re.compile(r"\[\[(event|doc|chat|log|asset):([^\]]+)\]\]")
NUMBER_PATTERN = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?%?(?![A-Za-z])")
CLAIM_MARKERS = (
    "提升", "降低", "减少", "增加", "节省", "改善", "解决", "上线", "发布",
    "完成", "采用", "用户", "故障率", "性能", "延迟", "收益", "影响",
)


def load_evidence(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    evidence_ids = set()
    for event in data.get("candidate_events", []):
        source_id = event.get("source_id") or ("event:" + event["commit"])
        evidence_ids.add(source_id)
        evidence_ids.add("event:" + event["commit"])
    for document in data.get("document_sources", []):
        source_id = document.get("source_id") or ("doc:" + document["path"])
        evidence_ids.add(source_id)
        evidence_ids.add("doc:" + document["path"])
    for key, prefix in (("chat_sources", "chat"), ("log_sources", "log"), ("asset_sources", "asset")):
        for item in data.get(key, []):
            source_id = item.get("source_id") or (f"{prefix}:" + item["path"])
            evidence_ids.add(source_id)
            evidence_ids.add(f"{prefix}:" + item["path"])
    return data, evidence_ids


def validate(report_text, evidence_ids, strict=False):
    errors = []
    warnings = []
    references = REFERENCE_PATTERN.findall(report_text)
    resolved = []
    for kind, value in references:
        reference = kind + ":" + value
        if reference not in evidence_ids:
            errors.append({"type": "unknown_reference", "reference": reference})
        else:
            resolved.append(reference)

    for line_number, raw_line in enumerate(report_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("---"):
            continue
        without_refs = REFERENCE_PATTERN.sub("", line)
        has_claim_marker = any(marker in without_refs for marker in CLAIM_MARKERS)
        has_number = bool(NUMBER_PATTERN.search(without_refs))
        if (has_claim_marker or has_number) and not REFERENCE_PATTERN.search(line):
            warnings.append({
                "type": "citationless_claim_line",
                "line": line_number,
                "text": line,
            })

    result = {
        "status": "error" if errors or (strict and warnings) else "ok",
        "strict": strict,
        "metrics": {
            "references_total": len(references),
            "references_resolved": len(resolved),
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
    }
    return result


def build_parser():
    parser = argparse.ArgumentParser(description="Validate evidence references in a zongjie report")
    parser.add_argument("--report", required=True)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--strict", action="store_true")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        evidence, evidence_ids = load_evidence(args.evidence)
        report_text = Path(args.report).read_text(encoding="utf-8")
        result = validate(report_text, evidence_ids, strict=args.strict)
        result["evidence_scope"] = {
            "repo": evidence.get("scan_meta", {}).get("repo"),
            "candidate_events": len(evidence.get("candidate_events", [])),
            "document_sources": len(evidence.get("document_sources", [])),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result["status"] == "error" else 0
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
