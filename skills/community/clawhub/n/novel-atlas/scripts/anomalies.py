#!/usr/bin/env python3
"""anomalies.py — 生成读者向疑点索引。

用法：
    python scripts/anomalies.py --book output/example-book
    python scripts/anomalies.py --book output/fictional --out output/fictional/review
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, book_of, load_data  # noqa: E402
from novel_atlas.anomaly_rules import anomaly_known, build_anomalies  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(description="生成疑点索引 anomalies.json")
    add_book(ap)
    ap.add_argument("--out", default="", help="输出目录（默认书目录）")
    ap.add_argument("--live", type=int, default=None,
                    help="把第 N 章当作当前章，用于算伏笔沉默时长；不给就用档案里最大的章")
    ap.add_argument("--cutoff", type=int, default=None,
                    help="只保留证据不晚于第 N 章的疑点，并按 N 作为 live 章")
    ap.add_argument("--list", action="store_true", help="打印疑点清单")
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()

    book = book_of(args.book)
    data = load_data(book)
    live = args.cutoff or args.live
    report = build_anomalies(data, live=live)
    if args.cutoff:
        from collections import Counter

        report["anomalies"] = [a for a in report["anomalies"] if anomaly_known(a, args.cutoff)]
        report["total"] = len(report["anomalies"])
        report["counts"] = dict(Counter(a.get("kind") for a in report["anomalies"]))
        report["cutoff_ch"] = args.cutoff
    out_dir = Path(args.out) if args.out else book
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "anomalies.json"
    # 产物统一 LF，避免 Windows 重建后 git status 出现假变更
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2))

    print(f"疑点 {report['total']} 条 → {out}")
    for kind, n in sorted(report["counts"].items(), key=lambda x: -x[1]):
        print(f"  {kind:24s} {n}")
    if args.list:
        for a in report["anomalies"][:80]:
            print(f"- [{a['severity']}/{a['confidence']}] {a['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
