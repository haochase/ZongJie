#!/usr/bin/env python3
"""Read-only scanner for explicitly selected Markdown/TXT work materials."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from scan_git_repo import BUDGETS, extract_doc_context, runtime_path, sensitive_path


def build_parser():
    parser = argparse.ArgumentParser(description="Scan selected Markdown/TXT work materials")
    parser.add_argument("--file", action="append", dest="files", help="File to scan, repeatable")
    parser.add_argument("--root", help="Directory to scan")
    parser.add_argument("--pattern", default="**/*.md")
    parser.add_argument("--budget", choices=sorted(BUDGETS), default="standard")
    parser.add_argument("--privacy", choices=("standard", "strict"), default="strict",
                        help="strict mode (default) redacts root path and sensitive document content")
    parser.add_argument("--out-file")
    return parser


def collect_files(args):
    selected = [Path(item).resolve() for item in (args.files or [])]
    root = Path(args.root).resolve() if args.root else None
    if root:
        if not root.is_dir():
            raise ValueError("--root must point to a directory")
        selected.extend(path.resolve() for path in root.glob(args.pattern) if path.is_file())
    if not selected:
        raise ValueError("provide --file or --root")
    unique = []
    seen = set()
    for path in selected:
        if path in seen:
            continue
        seen.add(path)
        if path.suffix.lower() not in {".md", ".markdown", ".txt"}:
            continue
        if not path.is_file():
            continue
        unique.append(path)
    return root, sorted(unique, key=lambda item: str(item).lower())


def relative_name(path, root, duplicate_names=None, index=0):
    if root:
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            pass
    if duplicate_names and duplicate_names[path.name] > 1:
        return "selected-%d/%s" % (index + 1, path.name)
    return path.name


def scan(args):
    root, paths = collect_files(args)
    privacy_mode = getattr(args, "privacy", "strict")
    cap = BUDGETS[args.budget]["excerpt"]
    documents = []
    excluded = []
    excluded_runtime = []
    duplicate_names = Counter(path.name for path in paths) if root is None else None
    for index, path in enumerate(paths):
        relative = relative_name(path, root, duplicate_names, index)
        if runtime_path(relative):
            excluded_runtime.append(relative)
            continue
        if sensitive_path(relative):
            excluded.append(relative)
            continue
        headings, excerpt, line_count, line_start, line_end = extract_doc_context(
            path, cap, redact=privacy_mode == "strict"
        )
        source_id = "doc:" + relative
        documents.append({
            "source_id": source_id,
            "source_refs": [source_id],
            "path": relative,
            "role": "user_selected_material",
            "headings": headings,
            "excerpt": excerpt,
            "line_count": line_count,
            "excerpt_line_start": line_start,
            "excerpt_line_end": line_end,
        })
    warnings = []
    if excluded:
        warnings.append("sensitive paths were skipped")
    if excluded_runtime:
        warnings.append("agent runtime paths were skipped")
    data = {
        "scan_meta": {
            "source_mode": "documents",
            "root": "<root>" if root and privacy_mode == "strict" else (str(root) if root else None),
            "privacy_mode": privacy_mode,
            "budget": args.budget,
            "files_requested": len(paths),
            "files_returned": len(documents),
            "excluded_sensitive_count": len(excluded),
            "excluded_runtime_count": len(excluded_runtime),
            "excluded_paths": excluded,
            "warnings": warnings,
        },
        "observed_stats": {
            "documents_scanned": len(documents),
            "files_requested": len(paths),
            "files_returned": len(documents),
        },
        "candidate_events": [],
        "document_sources": documents,
    }
    return data


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        data = scan(args)
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.out_file:
            output = Path(args.out_file).resolve()
            root = Path(args.root).resolve() if args.root else None
            if root and (output == root or root in output.parents):
                raise ValueError("--out-file must be outside --root")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(payload, encoding="utf-8")
            output_label = "<out-file>" if args.privacy == "strict" else str(output)
            print(json.dumps({"status": "written", "path": output_label,
                              "documents": len(data["document_sources"])}, ensure_ascii=False))
        else:
            print(payload, end="")
        return 0
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
