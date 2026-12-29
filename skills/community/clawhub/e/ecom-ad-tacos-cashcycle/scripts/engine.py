#!/usr/bin/env python3
"""跨境电商广告与周转测算，金额统一为美元。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨境电商广告 ACoS/TACoS、盈亏平衡 CPC 上限与备货现金周转周期（CCC）测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助测算，非最终审计结论。占资按30天月度GMV折算，现金按付款日预算测算。"
ZERO, HUNDRED = D("0"), D("100")
CENT = D("0.01")
RATIO = D("0.00000001")
FIELDS = """selling_price conversion_rate_pct pre_ad_margin_pct bid_cpc ad_spend
ad_revenue total_revenue transit_days dwell_days dso_days dpo_days lead_days
on_hand daily_units promo_multiplier reorder_units unit_cost available_cash promo_budget""".split()
POSITIVE = {"selling_price", "daily_units", "promo_multiplier", "reorder_units", "unit_cost"}
COUNTS = {"on_hand", "reorder_units"}


def plain(value, step=None):
    if step is not None:
        value = value.quantize(step, rounding=ROUND_HALF_UP)
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,8})?", raw):
        raise ValueError("仅支持普通十进制，整数部分最多18位，小数最多8位")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, D) else token(str(value))
    if (not n.is_finite() or n < ZERO or n >= D("1000000000000000000")
            or n.as_tuple().exponent < -8):
        raise ValueError(f"{key} 超出非负数范围")
    if key.endswith("_pct") and n > HUNDRED:
        raise ValueError(f"{key} 超过100%")
    if key in POSITIVE and not n:
        raise ValueError(f"{key} 必须为正")
    if key in COUNTS and n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须为整数")
    if key == "promo_multiplier" and n < D("1"):
        raise ValueError("促销倍数不得低于1")
    return n if n else ZERO


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 含重复键")
    return result


def parse(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失、多余或记录类型错误")


def simulate(sku, v, cap, alerts):
    def alert(level, code, message):
        alerts.append(dict(sku=sku, level=level, code=code, message=message))

    spend, paid, total = v["ad_spend"], v["ad_revenue"], v["total_revenue"]
    if paid > total:
        raise ValueError(f"{sku} 广告归因收入超过总收入")
    margin = v["pre_ad_margin_pct"]
    ceiling = v["selling_price"] * v["conversion_rate_pct"] * margin / (HUNDRED * HUNDRED)
    organic = total - paid
    if v["bid_cpc"] > ceiling:
        alert("CRITICAL", "CPC_BURN", "出价高于保本上限")
    # 用交叉相乘判断，避免显示精度影响边界。
    if spend and not total:
        alert("CRITICAL", "NO_SALES", "已有广告支出但无销售收入")
    elif spend * HUNDRED > cap * total:
        alert("CRITICAL", "TACOS_BURN", "TACoS 超过上限")
    if spend * HUNDRED > margin * paid:
        alert("WARNING", "AD_LOSS", "广告归因贡献不足以覆盖广告支出")

    dio = v["transit_days"] + v["dwell_days"]
    ccc = dio + v["dso_days"] - v["dpo_days"]
    capital = ccc * D("100000") / D("30")
    arrival = v["lead_days"] + v["transit_days"]
    demand = v["daily_units"] * v["promo_multiplier"]
    shortage = max(ZERO, demand * arrival - v["on_hand"])
    payment = v["reorder_units"] * v["unit_cost"]
    deficit = max(ZERO, payment + v["promo_budget"] - v["available_cash"])
    if shortage:
        alert("CRITICAL", "STOCKOUT", "到货前预计断货，有排名下滑风险")
    if deficit:
        alert("CRITICAL", "CASH_GAP", "补货付款与促销预算存在资金缺口")

    return dict(
        sku=sku, bid_cpc=plain(v["bid_cpc"]), break_even_cpc=plain(ceiling),
        break_even_acos_pct=plain(margin),
        acos_pct=plain(spend * HUNDRED / paid, RATIO) if paid else None,
        tacos_pct=plain(spend * HUNDRED / total, RATIO) if total else None,
        organic_halo_ratio=plain(organic / paid, RATIO) if paid else None,
        dio_days=plain(dio), dso_days=plain(v["dso_days"]), dpo_days=plain(v["dpo_days"]),
        ccc_days=plain(ccc), capital_per_100k=plain(capital, CENT),
        arrival_days=plain(arrival), promo_daily_units=plain(demand),
        cover_days=plain(v["on_hand"] / demand, RATIO),
        gap_days=plain(shortage / demand, RATIO), shortage_units=plain(shortage),
        reorder_payment=plain(payment), cash_deficit=plain(deficit))


def calculate(data):
    fields(data, {"items"}, {"tacos_cap_pct"})
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 1000:
        raise ValueError("items 需含1至1000条记录")
    with localcontext() as ctx:
        # 单项最多26位有效数字，需求最多三项相乘，保留额外除法保护位。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        cap = number(data.get("tacos_cap_pct", "12"), "tacos_cap_pct")
        rows, alerts, seen = [], [], set()
        for item in items:
            fields(item, {"sku", *FIELDS})
            sku = item["sku"]
            if not isinstance(sku, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sku):
                raise ValueError("sku 格式错误")
            if sku in seen:
                raise ValueError("sku 重复")
            seen.add(sku)
            values = {k: number(item[k], k) for k in FIELDS}
            rows.append(simulate(sku, values, cap, alerts))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tacos_cap_pct=plain(cap),
                    results=rows, alerts=alerts)


def demo():
    base = dict(sku="SKU-A", selling_price=50, conversion_rate_pct=10, pre_ad_margin_pct=30,
                bid_cpc="1.2", ad_spend=240, ad_revenue=1000, total_revenue=3000,
                transit_days=20, dwell_days=15, dso_days=10, dpo_days=15, lead_days=5,
                on_hand=500, daily_units=10, promo_multiplier=2, reorder_units=600,
                unit_cost=18, available_cash=12000, promo_budget=1000)
    return dict(items=[base, dict(base, sku="SKU-B", ad_spend=330),
                       dict(base, sku="SKU-C", bid_cpc=2, ad_spend=500,
                            promo_multiplier=3, promo_budget=2500)])


def markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"风险阈值均为{r['policy']}，TACoS 上限 {r['tacos_cap_pct']}%。",
             "金额单位为美元。自然光环比为自然收入与广告归因收入之比，— 表示分母为零。",
             "", "## 风险提示", "", "|SKU|级别|代码|说明|", "|---|---|---|---|"]
    for a in r["alerts"]:
        lines.append(f"|`{a['sku']}`|{a['level']}|{a['code']}|{a['message']}|")
    if not r["alerts"]:
        lines.append("||||无预警。|")
    sections = [
        ("广告保本", "出价 保本CPC上限 保本ACoS% ACoS% TACoS% 自然光环比",
         "bid_cpc break_even_cpc break_even_acos_pct acos_pct tacos_pct organic_halo_ratio"),
        ("现金周转", "DIO天 DSO天 DPO天 CCC天 每10万月GMV净占资",
         "dio_days dso_days dpo_days ccc_days capital_per_100k"),
        ("促销补货", "到货天数 日需求 覆盖天数 缺货天数 缺货量 货款 现金缺口",
         "arrival_days promo_daily_units cover_days gap_days shortage_units reorder_payment cash_deficit")]
    for title, labels, keys in sections:
        lines.extend(["", f"## {title}", "", "|SKU|" + labels.replace(" ", "|") + "|",
                      "|---|" + "---:|" * len(keys.split())])
        for row in r["results"]:
            values = [row[k] if row[k] is not None else "—" for k in keys.split()]
            lines.append(f"|`{row['sku']}`|" + "|".join(values) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        result = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(result))
    severe = any(a["level"] == "CRITICAL" for a in result["alerts"])
    return 2 if args.strict_exit and severe else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
