#!/usr/bin/env python3
"""Roll up local zongjie checkpoints into a chronological Markdown report."""

import argparse
import hashlib
import json
import sys
from pathlib import Path


def build_parser():
    parser = argparse.ArgumentParser(description="Roll up zongjie checkpoint files")
    parser.add_argument("--checkpoints-dir", default=".zongjie/checkpoints")
    parser.add_argument("--out-file")
    return parser


def load_checkpoints(directory):
    records = []
    for path in sorted(Path(directory).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if data.get("schema_version") != 1 or not data.get("report"):
            continue
        data["_path"] = str(path)
        records.append(data)
    records.sort(key=lambda item: (item.get("period", ""), item.get("created_at", ""), item.get("id", "")))
    return records


def render(records):
    lines = ["# zongjie 阶段快照汇总", "", "汇总内容来自用户确认后保存的本地 checkpoint 文件。", ""]
    seen = set()
    included = 0
    for record in records:
        digest = record.get("content_sha256") or hashlib.sha256(record["report"].encode("utf-8")).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        included += 1
        lines.extend([
            "## %s" % record.get("title", record.get("id", "未命名快照")),
            "",
            "- period: `%s`" % record.get("period", "unspecified"),
            "- checkpoint: `%s`" % record.get("id", ""),
            "",
            record["report"].rstrip(),
            "",
        ])
    if included == 0:
        lines.extend(["暂无可汇总的阶段快照。", ""])
    return "\n".join(lines)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    output = render(load_checkpoints(args.checkpoints_dir))
    if args.out_file:
        path = Path(args.out_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(output, encoding="utf-8")
        print(json.dumps({"status": "written", "path": str(path)}, ensure_ascii=False))
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
