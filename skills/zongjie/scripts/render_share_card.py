#!/usr/bin/env python3
"""Render explicitly public checkpoints as a self-contained HTML share card."""

import argparse
import html
import json
import sys
from pathlib import Path


TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} · zongjie</title>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    body {{ margin: 0; background: #f4f5f7; color: #17202a; }}
    main {{ max-width: 760px; margin: 48px auto; padding: 0 20px; }}
    article {{ background: #fff; border: 1px solid #e1e5ea; border-radius: 18px; padding: 34px; box-shadow: 0 12px 32px rgba(23, 32, 42, .08); }}
    .brand {{ color: #6b7280; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; }}
    h1 {{ margin: 12px 0 8px; font-size: 30px; }}
    .period {{ color: #667085; margin-bottom: 24px; }}
    .content {{ white-space: pre-wrap; line-height: 1.75; }}
    footer {{ color: #98a2b3; font-size: 12px; margin-top: 28px; }}
  </style>
</head>
<body><main><article>
  <div class="brand">zongjie · public checkpoint</div>
  <h1>{title}</h1>
  <div class="period">{period}</div>
  <div class="content">{report}</div>
  <footer>Generated from an explicitly public local checkpoint.</footer>
</article></main></body>
</html>
"""


def build_parser():
    parser = argparse.ArgumentParser(description="Render public zongjie checkpoints as static HTML")
    parser.add_argument("--checkpoint", action="append", required=True)
    parser.add_argument("--out-file", required=True)
    return parser


def load_public(paths):
    records = []
    for item in paths:
        data = json.loads(Path(item).read_text(encoding="utf-8"))
        if not data.get("shareable_public"):
            raise ValueError("checkpoint is not marked shareable_public: %s" % item)
        records.append(data)
    if not records:
        raise ValueError("provide at least one checkpoint")
    return records


def render(records):
    title = records[0].get("title", "阶段总结")
    period = records[0].get("period", "")
    report = "\n\n".join(record.get("report", "").strip() for record in records)
    return TEMPLATE.format(title=html.escape(title), period=html.escape(period), report=html.escape(report))


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        output = Path(args.out_file)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render(load_public(args.checkpoint)), encoding="utf-8")
        print(json.dumps({"status": "written", "path": str(output)}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
