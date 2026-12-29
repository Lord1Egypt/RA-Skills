#!/usr/bin/env python3
"""按发货件核算电商 SKU 利润与保本边界。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨境/国内电商 SKU 毛利底线、平台佣金/FBA 物流、汇损与退货率盈亏平衡测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作情景测算辅助工具，不构成最终审计、税务或定价意见。"
ZERO, ONE, HUNDRED, CENT = D("0"), D("1"), D("100"), D("0.01")
LANDED = ("cogs", "domestic_freight", "international_freight", "duty", "vat")
AMOUNTS = LANDED + ("price", "outbound", "pick_pack", "monthly_storage", "return_fee")
RATES = ("commission_pct", "payment_pct", "fx_pct", "return_pct", "damage_pct",
         "restock_loss_pct", "ad_share_pct")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("应为 JSON 对象")
    missing = set(required) - obj.keys()
    if missing:
        raise ValueError("缺少字段 " + ", ".join(sorted(missing)))
    if obj.keys() - set(required) - set(optional):
        raise ValueError("存在未定义字段")


def number(value, key, limit=HUNDRED, places=6):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 数字格式无效")
    n = D(value)
    if not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 范围 0 至 {limit}，最多 {places} 位小数")
    return n or ZERO


def fixed(n, step=CENT):
    if n is None:
        return None
    rounded = n.quantize(step, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def minimum_price(cost, slope):
    if slope <= ZERO:
        return None
    price = (cost / slope).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(CENT, price + CENT if price * slope < cost else price)


def audit(row, floor):
    fields(row, ("id", "channel", "storage_months") + AMOUNTS + RATES,
           ("acos_pct", "tacos_pct"))
    for key in ("id", "channel"):
        if not isinstance(row[key], str) or not re.fullmatch(
                r"[A-Za-z0-9一-龥][A-Za-z0-9一-龥_-]{0,63}", row[key]):
            raise ValueError(f"{key} 标识无效")
    if ("acos_pct" in row) == ("tacos_pct" in row):
        raise ValueError("acos_pct 与 tacos_pct 必须且只能提供一个")
    amounts = {k: number(row[k], k, D("999999999999"), 2) for k in AMOUNTS}
    price = amounts["price"]
    if not price:
        raise ValueError("price 必须大于零")
    months = number(row["storage_months"], "storage_months", D("1200"))
    rates = {k: number(row[k], k) / HUNDRED for k in RATES}
    share = rates["ad_share_pct"]
    key = "acos_pct" if "acos_pct" in row else "tacos_pct"
    ad_rate = number(row[key], key, D("10000")) / HUNDRED
    if key == "acos_pct" and not share:
        raise ValueError("广告归因占比为零时请用 tacos_pct")
    tacos = ad_rate * share if key == "acos_pct" else ad_rate

    returns = rates["return_pct"]
    kept = ONE - returns
    revenue = price * kept
    landed = sum((amounts[k] for k in LANDED), ZERO)
    # Damaged units are written off once. Only intact returns can lose restocking value.
    damage = rates["damage_pct"]
    loss = landed * returns * (damage + (ONE - damage) * rates["restock_loss_pct"])
    costs = dict(sold_goods=landed * kept, return_loss=loss,
                 return_handling=returns * amounts["return_fee"],
                 outbound=amounts["outbound"], pick_pack=amounts["pick_pack"],
                 storage=months * amounts["monthly_storage"])
    base = sum(costs.values(), ZERO)
    pre_ad = kept * (ONE - rates["commission_pct"]) - rates["payment_pct"] - rates["fx_pct"]
    slope = pre_ad - tacos
    costs.update(commission=revenue * rates["commission_pct"],
                 payment=price * rates["payment_pct"], fx=price * rates["fx_pct"],
                 ads=price * tacos)
    total = sum(costs.values(), ZERO)
    profit = revenue - total
    budget = price * pre_ad - base
    alerts = []
    if profit < ZERO:
        alerts.append("NEGATIVE_MARGIN")
    if not revenue:
        alerts.append("NO_NET_REVENUE")
    elif profit * HUNDRED < revenue * floor:
        alerts.append("BELOW_FLOOR")
    if slope <= ZERO and (slope or base):
        alerts.append("NO_BREAK_EVEN")
    # Zero slope with zero fixed cost breaks even at every positive price.
    breakeven = CENT if not slope and not base else minimum_price(base, slope)
    return dict(id=row["id"], channel=row["channel"], price=fixed(price),
                landed=fixed(landed), refund=fixed(price * returns),
                net_revenue=fixed(revenue), costs={k: fixed(v) for k, v in costs.items()},
                total_cost=fixed(total), net_profit=fixed(profit),
                exact_profit=format(profit or ZERO, "f"),
                net_margin_pct=fixed(profit * HUNDRED / revenue) if revenue else None,
                roi_pct=fixed(profit * HUNDRED / total) if total else None,
                tacos_pct=fixed(tacos * HUNDRED),
                break_even_price=fixed(breakeven),
                max_acos_pct=fixed(budget * HUNDRED / (price * share))
                if share and budget >= ZERO else None,
                level="CRITICAL" if alerts else "OK", alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("skus",), ("margin_floor_pct",))
        floor = number(data.get("margin_floor_pct", "10"), "margin_floor_pct")
        if not isinstance(data["skus"], list) or not data["skus"]:
            raise ValueError("skus 必须为非空数组")
        rows, seen = [], set()
        for index, row in enumerate(data["skus"]):
            try:
                result = audit(row, floor)
                if result["id"] in seen:
                    raise ValueError("重复 id")
            except ValueError as exc:
                raise ValueError(f"skus[{index}] {exc}") from exc
            seen.add(result["id"])
            rows.append(result)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    margin_floor_pct=fixed(floor, D("0.000001")), skus=rows)


def demo():
    item = dict(id="A-01", channel="FBA", price="129.90", cogs=42, domestic_freight=2,
                international_freight=6, duty=3, vat=1, outbound=5, pick_pack=3,
                monthly_storage="0.50", storage_months=2, return_fee=4,
                commission_pct=15, payment_pct=2, fx_pct=1, return_pct=8,
                damage_pct=20, restock_loss_pct=5, ad_share_pct=40, acos_pct=20)
    return dict(skus=[item, dict(item, id="B-02", channel="国内仓", price=65,
                                 international_freight=0, duty=0, fx_pct=0, return_pct=30)])


LABELS = dict(sold_goods="留存商品成本", return_loss="退货货损", return_handling="退货处理",
              outbound="出库运费", pick_pack="拣配", storage="仓储", commission="佣金",
              payment="支付", fx="汇损", ads="广告")
REASONS = dict(NEGATIVE_MARGIN="净亏损", BELOW_FLOOR="低于净利率底线",
               NO_NET_REVENUE="无净收入", NO_BREAK_EVEN="无正价可保本")


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"每发出一件，净利率底线 {report['margin_floor_pct']}%（{POLICY}）。"
             "金额沿用输入币种。— 表示无解或无法定义。", ""]
    for r in report["skus"]:
        reasons = "、".join(REASONS[a] for a in r["alerts"])
        lines += [f"## {r['channel']} / {r['id']} · {r['level']} {reasons}", "",
                  f"售价 {r['price']}，到仓成本 {r['landed']}，预计退款 {r['refund']}，"
                  f"净收入 {r['net_revenue']}，总成本 {r['total_cost']}。", "",
                  "|成本项|金额|", "|---|---:|"]
        lines.extend(f"|{LABELS[k]}|{v}|" for k, v in r["costs"].items())
        lines += ["", "|净利润|净利率 %|ROI %|保本售价|TACoS %|保本 ACoS 上限 %|",
                  "|---:|---:|---:|---:|---:|---:|",
                  "|" + "|".join(r[k] or "—" for k in (
                      "net_profit", "net_margin_pct", "roi_pct", "break_even_price",
                      "tacos_pct", "max_acos_pct")) + "|", "",
                  f"未舍入净利润 {r['exact_profit']}。", ""]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower() or len(token) > 20:
        raise ValueError("请输入普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_number, parse_float=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and any(r["alerts"] for r in report["skus"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
