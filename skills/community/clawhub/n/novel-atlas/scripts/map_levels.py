#!/usr/bin/env python3
"""map_levels.py — 输出地图 M0–M4 成熟度分级。

用法：
    python scripts/map_levels.py --book output/example-book
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, book_of, load_data  # noqa: E402
from novel_atlas.map_levels import compute_map_levels  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(description="输出地图 M0–M4 成熟度分级")
    add_book(ap)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    data = load_data(book_of(args.book))
    print(json.dumps(compute_map_levels(data), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
