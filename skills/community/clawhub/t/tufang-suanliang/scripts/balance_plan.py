#!/usr/bin/env python3
"""土方平衡调配：可利用回填方、外弃、缺方外购、运输量（虚方）。

输入可以是 volume_calc 的 quantity-result（带 strata 分账），也可以是手工给定
的挖方分土类表。所有换算系数来自 rules/换算.json，不在此处硬编码。

退出码
  0   成功
  22  输入不可用（缺挖方数据或填方需求）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "rules" / "换算.json"

EXIT_OK = 0
EXIT_BAD_INPUT = 22


def load_rules() -> dict:
    return json.loads(RULES.read_text(encoding="utf-8"))


def factor(rules: dict, src: str, dst: str) -> float:
    try:
        return float(rules["状态换算"][src][dst])
    except KeyError:
        raise SystemExit(f"换算表无 {src} → {dst}")


def main() -> int:
    ap = argparse.ArgumentParser(description="土方平衡调配")
    ap.add_argument("--result", help="volume_calc 的 quantity-result.json（含 strata）")
    ap.add_argument("--dig", help='手工挖方分土类：{"素填土":8000,"淤泥":300}')
    ap.add_argument("--fill", type=float, default=None, help="填方需求（夯实后，m³）")
    ap.add_argument("--backfill", default=None,
                    help="volume_calc backfill 结果 JSON；自动取夯实后合计，并区分场内/外购")
    ap.add_argument("--haul-km", type=float, default=None, help="外弃运距（km），仅记录")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.fill is None and not args.backfill:
        ap.error("需给 --fill 或 --backfill")

    rules = load_rules()
    no_fill = set(rules["土类分级"]["不可回填"])
    strip = set(rules["土类分级"]["需单独剥离"])

    dig: dict[str, float] = {}
    if args.result:
        res = json.loads(Path(args.result).read_text(encoding="utf-8"))
        for s in res.get("strata") or []:
            dig[s["soil_class"]] = dig.get(s["soil_class"], 0) + float(s["volume_m3"])
        if not dig:
            print("结果文件无 strata 分账，请加 --with-strata 重算，或改用 --dig")
            return EXIT_BAD_INPUT
    elif args.dig:
        dig = {k: float(v) for k, v in json.loads(args.dig).items()}
    else:
        print("需给 --result 或 --dig")
        return EXIT_BAD_INPUT

    total_dig = sum(dig.values())
    usable = {k: v for k, v in dig.items() if k not in no_fill}
    unusable = {k: v for k, v in dig.items() if k in no_fill}

    usable_sum = sum(usable.values())
    unusable_sum = sum(unusable.values())

    # 填方需求：来自回填结果时区分场内与外购，外购材料不消耗挖方
    bf_info = None
    fill_compacted = 0.0
    fill_onsite_compacted = 0.0
    if args.backfill:
        bf = json.loads(Path(args.backfill).read_text(encoding="utf-8"))
        if bf.get("spec") != "earthwork-backfill/v1":
            print("--backfill 需 earthwork-backfill/v1 结果")
            return EXIT_BAD_INPUT
        items = [r for r in bf.get("items") or [] if float(r.get("volume_compacted_m3") or 0) > 0]
        fill_compacted = sum(float(r["volume_compacted_m3"]) for r in items)
        fill_onsite_compacted = sum(
            float(r["volume_compacted_m3"]) for r in items if r.get("source") == "场内"
        )
        bf_info = {
            "compacted_m3": round(fill_compacted, 1),
            "onsite_compacted_m3": round(fill_onsite_compacted, 1),
            "purchased_compacted_m3": round(fill_compacted - fill_onsite_compacted, 1),
            "excluded_items": [e.get("id") for e in (bf.get("excluded_items") or [])],
            "blockers": bf.get("blockers") or [],
        }
        if bf_info["blockers"]:
            print("回填结果存在阻断项，平衡结论不可用：")
            for b in bf_info["blockers"]:
                print(f"  - {b}")
            return EXIT_BAD_INPUT
    if args.fill is not None:
        # 手工给填方时，视为全部需由场内土方解决
        fill_compacted = args.fill
        fill_onsite_compacted = args.fill

    # 只有场内部分需要备土；外购材料自带采购量，不占挖方
    need_natural = fill_onsite_compacted * factor(rules, "夯实后", "天然密实")

    surplus = max(0.0, usable_sum - need_natural)
    shortfall = max(0.0, need_natural - usable_sum)

    # 外弃 = 不可利用 + 富余可利用，全部按天然密实，运输折虚方
    waste_natural = unusable_sum + surplus
    waste_loose = waste_natural * factor(rules, "天然密实", "虚方")

    # 缺方外购：按虚方进场（运输口径），备土按天然密实
    buy_loose = shortfall * factor(rules, "天然密实", "虚方")

    out = {
        "spec": "earthwork-balance/v1",
        "dig_by_soil_m3": {k: round(v, 1) for k, v in dig.items()},
        "total_dig_m3": round(total_dig, 1),
        "fill_demand_compacted_m3": round(fill_compacted, 1),
        "fill_onsite_compacted_m3": round(fill_onsite_compacted, 1),
        "fill_demand_natural_m3": round(need_natural, 1),
        "backfill_source": bf_info,
        "usable_backfill_m3": round(usable_sum, 1),
        "unusable_m3": round(unusable_sum, 1),
        "surplus_usable_m3": round(surplus, 1),
        "shortfall_natural_m3": round(shortfall, 1),
        "waste_natural_m3": round(waste_natural, 1),
        "waste_loose_m3": round(waste_loose, 1),
        "buy_natural_m3": round(shortfall, 1),
        "buy_loose_m3": round(buy_loose, 1),
        "stripping_required": sorted(k for k in dig if k in strip),
        "haul_km": args.haul_km,
        "conclusion": (
            "自身平衡有余，需外弃" if shortfall == 0 and waste_natural > 0
            else ("自身平衡不足，需外购土" if shortfall > 0 else "恰好平衡")
        ),
        "coefficients_used": {
            "夯实后→天然密实": factor(rules, "夯实后", "天然密实"),
            "天然密实→虚方": factor(rules, "天然密实", "虚方"),
        },
        "note": "折算系数来自 rules/换算.json；不同地区定额系数可能不同，须按项目所在地覆盖。",
    }

    p = Path(args.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"平衡结果：{p}")
    print(f"挖方合计 {total_dig:,.1f} m³（可利用 {usable_sum:,.1f} / 不可利用 {unusable_sum:,.1f}）")
    print(f"填方需求 {fill_compacted:,.1f} m³（夯实后）"
          + (f"，其中场内可抵扣 {fill_onsite_compacted:,.1f} m³" if bf_info else "")
          + f" → 折天然密实 {need_natural:,.1f} m³")
    if bf_info and bf_info["purchased_compacted_m3"]:
        print(f"  外购材料 {bf_info['purchased_compacted_m3']:,.1f} m³（夯实后）不占挖方，另计采购")
    if shortfall > 0:
        print(f"缺方 {shortfall:,.1f} m³（天然密实），外购虚方 {buy_loose:,.1f} m³")
    if surplus > 0:
        print(f"富余可利用土 {surplus:,.1f} m³")
    print(f"外弃 {waste_natural:,.1f} m³（天然密实）→ 运输虚方 {waste_loose:,.1f} m³")
    if out["stripping_required"]:
        print(f"须单独剥离：{'、'.join(out['stripping_required'])}")
    if unusable:
        for k, v in unusable.items():
            print(f"  不可回填：{k} {v:,.1f} m³ → 全部外弃")
    print(f"结论：{out['conclusion']}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
