#!/usr/bin/env python3
"""project.py — 把全书档案投影成「只看前 N 章」的独立数据副本。

官方子集投影入口：filter_data + 祖先闭包 + 文本安全策略 + coverage 重算
+ 自动 validate，一步到位。产物是 `data.json`，可直接喂给 `build.py` 出单页地图集。

用法：
    python scripts/project.py --book output/example-book --cutoff 50
    python scripts/project.py --book output/example-book --cutoff 200 --text strict
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, book_of, load_data  # noqa: E402
from novel_atlas.cutoff import filter_data  # noqa: E402
from validate import Report, validate  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(description="按章投影独立数据副本（自动校验）")
    add_book(ap)
    ap.add_argument("--cutoff", type=int, required=True, help="冻结到第 N 章")
    ap.add_argument("--out", default="", help="输出目录（默认 <book>/project-<N>）")
    ap.add_argument("--name", default="data.json", help="输出文件名（默认 data.json）")
    ap.add_argument("--text", choices=["safe", "strict", "raw"], default="safe",
                    help="safe=优先安全简介并标记老数据；strict=隐藏无安全版的简介；raw=不处理")
    ap.add_argument("--skip-validate", action="store_true", help="校验出错也写出产物")
    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()

    if args.cutoff < 1:
        raise SystemExit("--cutoff 必须是正整数")

    book = book_of(args.book)
    data = load_data(book)
    redact = {"safe": True, "strict": "strict", "raw": False}[args.text]
    projected = filter_data(data, args.cutoff, redact_text=redact)

    rep = Report()
    validate(projected, rep)
    for rule, msg in rep.warnings[:20]:
        print(f"  ! [{rule}] {msg}")
    if rep.errors:
        for rule, msg in rep.errors[:20]:
            print(f"  ✗ [{rule}] {msg}", file=sys.stderr)
        print(f"投影校验失败：{len(rep.errors)} 个错误", file=sys.stderr)
        if not args.skip_validate:
            return 1

    out_dir = Path(args.out) if args.out else book / f"project-{args.cutoff}"
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / args.name
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(projected, ensure_ascii=False, indent=2))

    reader = projected.get("_reader") or {}
    print(f"投影  第 {reader.get('cutoff_ch')} / {reader.get('chapter_max')} 章 → {dst}")
    print(f"校验  错误 {len(rep.errors)} · 警告 {len(rep.warnings)}")
    print(f"文本  {args.text}（未标安全的简介由页面提示「简介含全书信息」）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
