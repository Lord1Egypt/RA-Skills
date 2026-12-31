#!/usr/bin/env python3
"""Deterministic local text segmentation helper.

This module does not call Feishu and does not create fake document IDs or URLs.
Use a real Feishu connector or authenticated browser workflow for mutations.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import List


def split_content(content: str, max_chars: int = 500) -> List[str]:
    """Split text at headings and paragraph boundaries where possible."""
    if max_chars < 1:
        raise ValueError("max_chars must be positive")

    blocks = content.replace("\r\n", "\n").split("\n\n")
    segments: List[str] = []
    current = ""

    for block in blocks:
        block = block.strip("\n")
        if not block:
            continue
        candidate = f"{current}\n\n{block}" if current else block
        if current and len(candidate) > max_chars:
            segments.append(current)
            current = block
        else:
            current = candidate

    if current:
        segments.append(current)

    return segments


def main() -> int:
    parser = argparse.ArgumentParser(description="Split Feishu document content locally")
    parser.add_argument("--max-chars", type=int, default=500)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    content = sys.stdin.read()
    segments = split_content(content, args.max_chars)
    if args.json:
        json.dump(segments, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        for index, segment in enumerate(segments, 1):
            print(f"--- segment {index}/{len(segments)} ---")
            print(segment)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
