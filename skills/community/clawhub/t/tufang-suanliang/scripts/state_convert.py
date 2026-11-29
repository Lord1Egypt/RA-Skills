#!/usr/bin/env python3
"""体积状态换算与土类查询。

系数表在 rules/换算.json，不在脚本里硬编码，便于按地区定额覆盖。

用法：
  state_convert.py --value 1000 --from 夯实后 --to 天然密实
  state_convert.py --value 1000 --from 天然密实 --to 虚方 --show-all
  state_convert.py --soil 淤泥
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT / "rules" / "换算.json"

EXIT_OK = 0
EXIT_BAD_INPUT = 22


def main() -> int:
    ap = argparse.ArgumentParser(description="体积状态换算与土类查询")
    ap.add_argument("--value", type=float, default=None)
    ap.add_argument("--from", dest="src", default=None)
    ap.add_argument("--to", dest="dst", default=None)
    ap.add_argument("--show-all", action="store_true")
    ap.add_argument("--soil", default=None, help="查询某土类的可回填性与是否需剥离")
    args = ap.parse_args()

    rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    table = rules["状态换算"]

    if args.soil:
        g = rules["土类分级"]
        s = args.soil
        known = g["土方"] + g["石方"]
        if s not in known:
            print(f"未知土类：{s}")
            print(f"可用：{'、'.join(known)}")
            return EXIT_BAD_INPUT
        group = "石方" if s in g["石方"] else "土方"
        print(f"土类：{s}（{group}）")
        print(f"可回填：{'否' if s in g['不可回填'] else '是'}")
        print(f"须单独剥离：{'是' if s in g['需单独剥离'] else '否'}")
        if s in g["石方"]:
            print("提示：石方开挖工艺与土方不同，单价按石方档，不得与土方合并计量。")
        return EXIT_OK

    if args.value is None or not args.src or not args.dst:
        print("需给 --value --from --to，或 --soil")
        return EXIT_BAD_INPUT

    if args.src not in table:
        print(f"未知状态：{args.src}（可选 {'、'.join(table)}）")
        return EXIT_BAD_INPUT
    row = table[args.src]
    if args.dst not in row or args.dst == "说明":
        print(f"{args.src} 无到 {args.dst} 的系数")
        return EXIT_BAD_INPUT

    k = row[args.dst]
    print(f"{args.value:,.2f} m³（{args.src}）× {k} = {args.value * k:,.2f} m³（{args.dst}）")
    print(f"依据：rules/换算.json「{args.src} → {args.dst}」")

    if args.show_all:
        print()
        print(f"以 {args.value:,.2f} m³ 为基准的全部折算：")
        for st, coef in row.items():
            if st == "说明":
                continue
            print(f"  {st:<6} {args.value * coef:>12,.2f} m³   (×{coef})")
        note = row.get("说明")
        if note:
            print(f"注：{note}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
