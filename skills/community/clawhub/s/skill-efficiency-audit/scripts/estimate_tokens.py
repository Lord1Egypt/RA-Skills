#!/usr/bin/env python3
"""Estimate the context-token footprint of a skill directory.

Heuristic: est_tokens = chars / 4 (approximate by design — never quote as exact).
Binary files are counted by bytes. Stdlib only.

Usage:
  python estimate_tokens.py <skill-dir>            # human table
  python estimate_tokens.py <skill-dir> --json     # machine-readable (baseline.json)
"""
import argparse
import json
import os
import sys


def walk(root):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            try:
                with open(path, "rb") as fh:
                    data = fh.read()
            except OSError as exc:
                files.append({"path": rel, "error": str(exc)})
                continue
            try:
                chars = len(data.decode("utf-8"))
                binary = False
            except UnicodeDecodeError:
                chars = len(data)
                binary = True
            files.append({
                "path": rel,
                "bytes": len(data),
                "chars": chars,
                "binary": binary,
                "est_tokens": max(1, chars // 4) if chars else 0,
            })
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", help="skill directory to measure")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    args = ap.parse_args()

    if not os.path.isdir(args.path):
        print(f"error: not a directory: {args.path}", file=sys.stderr)
        return 2

    files = walk(args.path)
    total = sum(f.get("est_tokens", 0) for f in files)
    payload = {
        "path": os.path.abspath(args.path),
        "heuristic": "chars/4, approximate",
        "file_count": len(files),
        "total_est_tokens": total,
        "files": files,
    }

    if args.json:
        print(json.dumps(payload, indent=1))
        return 0

    print(f"{'file':<56} {'bytes':>9} {'est_tokens':>10}")
    for f in files:
        if "error" in f:
            print(f"{f['path']:<56} {'ERR':>9} {'-':>10}")
        else:
            mark = " (binary)" if f.get("binary") else ""
            print(f"{f['path']:<56} {f['bytes']:>9} {f['est_tokens']:>10}{mark}")
    print(f"{'TOTAL (' + str(len(files)) + ' files)':<56} {'':>9} {total:>10}")
    print("chars/4 heuristic — approximate, never quote as exact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
