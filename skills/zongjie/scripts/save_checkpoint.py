#!/usr/bin/env python3
"""Save a user-confirmed zongjie report as a local checkpoint."""

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

from validate_report import load_evidence, validate


REFERENCE_PATTERN = re.compile(r"\[\[(?:event|doc|chat|log|asset):[^\]]+\]\]")


def slugify(value):
    value = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]+", "-", value.strip()).strip("-")
    return value.lower() or "checkpoint"


def build_parser():
    parser = argparse.ArgumentParser(description="Save a confirmed zongjie report as a checkpoint")
    parser.add_argument("--report", required=True, help="Markdown report path")
    parser.add_argument("--evidence", required=True, help="Evidence JSON path")
    parser.add_argument("--title", required=True)
    parser.add_argument("--period", default="unspecified")
    parser.add_argument("--checkpoint-dir", default=".zongjie/checkpoints")
    parser.add_argument("--id")
    parser.add_argument("--confirmed", action="store_true", help="Confirm that the report was reviewed")
    return parser


def save_checkpoint(args):
    if not args.confirmed:
        raise ValueError("checkpoint saving requires --confirmed after the report has been reviewed")
    report_path = Path(args.report).resolve()
    evidence_path = Path(args.evidence).resolve()
    report_text = report_path.read_text(encoding="utf-8")
    evidence, evidence_ids = load_evidence(evidence_path)
    validation = validate(report_text, evidence_ids, strict=False)
    if validation["errors"]:
        raise ValueError("report contains unknown evidence references")
    created_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    digest = hashlib.sha256(report_text.encode("utf-8")).hexdigest()
    checkpoint_id = args.id or "%s-%s" % (dt.date.today().isoformat(), slugify(args.title))
    payload = {
        "schema_version": 1,
        "id": checkpoint_id,
        "created_at": created_at,
        "title": args.title,
        "period": args.period,
        "report": report_text,
        "source_refs": sorted(set(REFERENCE_PATTERN.findall(report_text))),
        "content_sha256": digest,
        "evidence_scope": {
            "repo": evidence.get("scan_meta", {}).get("repo"),
            "candidate_events": len(evidence.get("candidate_events", [])),
            "document_sources": len(evidence.get("document_sources", [])),
        },
        "shareable_public": False,
    }
    output_dir = Path(args.checkpoint_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / (slugify(checkpoint_id) + ".json")
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output_path, payload


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    try:
        output_path, payload = save_checkpoint(parser.parse_args(argv))
    except (OSError, ValueError, json.JSONDecodeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps({"status": "saved", "path": str(output_path), "id": payload["id"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
