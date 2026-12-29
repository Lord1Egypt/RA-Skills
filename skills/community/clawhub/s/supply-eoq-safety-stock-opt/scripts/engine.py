#!/usr/bin/env python3
"""多 SKU 连续批量补货与库存分级。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "供应链经济订货批量（EOQ）、动态安全库存、再订货点与 ABC-XYZ 库存分级优化器"
NOTICE = "仅作库存决策辅助工具，不构成最终审计意见或采购指令。"
ZERO, TWO, HUNDRED = D("0"), D("2"), D("100")
DEFAULTS = dict(a_pct="80", b_pct="95", x_cv="0.5", y_cv="1")
# 单侧标准正态分位数，键为百分数。
Z = {D(k): D(v) for k, v in (
    ("90", "1.281551565" "544600467"),
    ("91", "1.340755033" "690216380"),
    ("92", "1.405071560" "309632556"),
    ("93", "1.475791028" "179170735"),
    ("94", "1.554773594" "596853541"),
    ("95", "1.644853626951472715"),
    ("96", "1.750686071" "252169979"),
    ("97", "1.880793608" "151250939"),
    ("97.5", "1.959963984540054236"),
    ("98", "2.053748910631823053"),
    ("99", "2.326347874040841101"),
    ("99.5", "2.575829303548900761"),
    ("99.9", "3.090232306167813542"),
)}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数值格式错误")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= D("1e12")
            or n.as_tuple().exponent < -6 or (positive and not n)):
        raise ValueError(f"{key} 越界或精度无效")
    return n or ZERO


def fixed(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def display(value):
    return fixed(value.quantize(D("1e-24"), rounding=ROUND_HALF_UP))


def money(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def optimize(tiers, demand, fee, holding, safety_scaled, days):
    if not isinstance(tiers, list) or not 1 <= len(tiers) <= 100:
        raise ValueError("prices 需要 1 至 100 档")
    prices = []
    for tier in tiers:
        fields(tier, "min_qty unit_price")
        low = number(tier["min_qty"], "min_qty")
        price = number(tier["unit_price"], "unit_price", True)
        if (not prices and low) or (prices and (low <= prices[-1][0] or price >= prices[-1][1])):
            raise ValueError("首档从 0 起，起点须严格递增且单价严格递减")
        prices.append((low, price))

    ds = demand * fee
    eoq = (TWO * ds / holding).sqrt()
    safety_cost_scaled = safety_scaled * holding
    candidates = []
    for i, (low, price) in enumerate(prices):
        q = max(eoq, low)
        # EOQ 达到下一档时，本档内任意批量均被下一档起点支配。
        if i + 1 < len(prices) and q >= prices[i + 1][0]:
            continue
        if not demand and low:
            break
        frequency = demand / q if q else ZERO
        purchase = demand * price
        if q == eoq:
            # EOQ 处订货费和周期库存持有费均为 √(DSH/2)，也涵盖零需求。
            cycle_cost = (ds * holding / TWO).sqrt()
            order_num, denominator = cycle_cost, D(1)
        else:
            cycle_cost = q * holding / TWO
            order_num, denominator = ds, q
        # 先合并分子再除，年订货次数仅用于展示。安全库存持有费各档相同。
        cost_num = (purchase + cycle_cost) * denominator + order_num
        ordering = order_num / denominator
        carrying = (cycle_cost * days + safety_cost_scaled) / days
        total = (cost_num * days + safety_cost_scaled * denominator) / (denominator * days)
        row = dict(min_qty=fixed(low), unit_price=fixed(price), quantity=display(q),
                   orders_per_year=display(frequency), cycle_stock=display(q / TWO),
                   purchase=money(purchase), ordering=money(ordering),
                   holding=money(carrying), total=money(total))
        # 候选按 Q 递增，仅严格更低时替换，平局保留较小批量。
        if not candidates:
            better = True
        elif best_q == eoq:
            # 比较本档成本与首个候选的采购费 + √(2DSH)，正差平方后比较。
            delta = cost_num - best_purchase * denominator
            better = delta <= ZERO or delta * delta < TWO * ds * holding * denominator ** TWO
        else:
            # 两个折扣起点直接交叉相乘，避免循环小数破坏精确平局。
            better = cost_num * best_q < best_num * denominator
        if better:
            best_q, best_purchase, best_num, best = q, purchase, cost_num, row
            # Q × H 在 EOQ 处为 √(2DSH)，从周期持有费还原可避开循环小数 Q。
            best_q_holding = TWO * cycle_cost
        candidates.append(row)
    return prices[0][1], eoq, best_q_holding, best, candidates


def analyze(item, days, policy):
    fields(item, "id annual_demand order_cost holding_cost daily_std lead_days lead_std "
                 "service_pct current_on_hand on_order prices")
    sku = item["id"]
    if not isinstance(sku, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", sku):
        raise ValueError("id 格式错误")
    values = {k: number(v, k, k in ("order_cost", "holding_cost"))
              for k, v in item.items() if k not in ("id", "prices")}
    demand, sigma = values["annual_demand"], values["daily_std"]
    lead, spread = values["lead_days"], values["lead_std"]
    level = values["service_pct"]
    if level not in Z:
        raise ValueError("service_pct 不在分位表内")
    if (not demand and sigma) or (not lead and spread):
        raise ValueError("非负变量均值为零时标准差必须为零")
    # 将年天数移到根号外，避免日均值先舍入影响边界。
    variance_scaled = lead * (sigma * days) ** TWO + (demand * spread) ** TWO
    safety_scaled = Z[level] * variance_scaled.sqrt()
    safety = safety_scaled / days
    rop = demand * lead / days + safety
    holding = values["holding_cost"]
    base, eoq, q_holding, best, candidates = optimize(
        item["prices"], demand, values["order_cost"], holding, safety_scaled, days)
    hand = values["current_on_hand"]
    position = hand + values["on_order"]
    # 异常现货以 H × 年天数为分母，先乘首档价再除，保留恰好半分的占资。
    scale = holding * days
    excess_num = max(ZERO, (hand * holding - q_holding) * days - safety_scaled * holding)
    alerts = []
    if not demand:
        cv, xyz = None, "Z"
        if hand:
            alerts.append("DEAD_STOCK")
    else:
        cv = display(sigma * days / demand)
        xyz = ("X" if sigma * days <= policy["x_cv"] * demand else
               "Y" if sigma * days <= policy["y_cv"] * demand else "Z")
        gap = position * days - demand * lead
        if gap < ZERO or gap * gap < Z[level] ** TWO * variance_scaled:
            alerts.append("STOCKOUT")
        if excess_num:
            alerts.append("OVERSTOCK")
    value = demand * base
    row = dict(id=sku, annual_value=money(value), cv=cv, xyz=xyz,
               daily_mean=display(demand / days), service_pct=fixed(level), z=fixed(Z[level]),
               safety_stock=display(safety), rop=display(rop), position=fixed(position),
               eoq=display(eoq), best=best, candidates=candidates,
               excess_qty=display(excess_num / scale), tied_capital=money(excess_num * base / scale))
    return value, row, alerts


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        fields(data, "skus", "year_days policy")
        days = number(data.get("year_days", 365), "year_days", True)
        if days != days.to_integral_value() or days > D("366"):
            raise ValueError("year_days 须为 1 至 366 的整数")
        config = data.get("policy", {})
        fields(config, "", " ".join(DEFAULTS))
        policy = {k: number(config.get(k, v), k) for k, v in DEFAULTS.items()}
        if not (ZERO < policy["a_pct"] < policy["b_pct"] < HUNDRED
                and policy["x_cv"] < policy["y_cv"]):
            raise ValueError("ABC 或 XYZ 分界顺序错误")
        items = data["skus"]
        if not isinstance(items, list) or not 1 <= len(items) <= 1000:
            raise ValueError("skus 需要 1 至 1000 条记录")
        results = [analyze(item, days, policy) for item in items]
        if len({row["id"] for _, row, _ in results}) != len(results):
            raise ValueError("id 重复")
        results.sort(key=lambda x: (-x[0], x[1]["id"]))
        total = sum((v for v, _, _ in results), ZERO)
        cumulative = ZERO
        rows, alerts = [], []
        for value, row, codes in results:
            cumulative += value
            scaled = cumulative * HUNDRED
            abc = ("C" if not value else "A" if scaled <= total * policy["a_pct"]
                   else "B" if scaled <= total * policy["b_pct"] else "C")
            row.update(abc=abc, box=abc + row["xyz"],
                       cumulative_pct=display(scaled / total) if total else None)
            rows.append(row)
            for code in codes:
                alerts.append(dict(id=row["id"], code=code,
                                   level="CRITICAL" if code == "STOCKOUT" else "WARNING"))
        return dict(title=TITLE, disclaimer=NOTICE, policy_status="拟议 / PENDING_POLICY_PARAM",
                    year_days=fixed(days), policy={k: fixed(v) for k, v in policy.items()},
                    total_annual_value=money(total), skus=rows, alerts=alerts)


def build_demo_data():
    common = dict(order_cost=60, holding_cost=4, daily_std=3, lead_days=5,
                  lead_std=1, service_pct=95, current_on_hand=80, on_order=0,
                  prices=[dict(min_qty=0, unit_price=20), dict(min_qty=400, unit_price=19)])
    return dict(skus=[
        dict(common, id="MAT-A", annual_demand=3650, current_on_hand=20),
        dict(common, id="MAT-B", annual_demand=1095, current_on_hand=500),
        dict(common, id="MAT-C", annual_demand=365, daily_std=2),
        dict(common, id="MAT-D", annual_demand=0, daily_std=0),
    ])


def markdown_id(sku):
    return sku.replace("_", r"\_")


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"策略参数均为{report['policy_status']}。年天数 {report['year_days']}，"
             f"ABC 分界 {p['a_pct']}% / {p['b_pct']}%，XYZ 分界 {p['x_cv']} / {p['y_cv']}。",
             f"基准年耗用总额 {report['total_annual_value']} 元。", "", "## 风险提示", ""]
    labels = dict(STOCKOUT="库存位置低于再订货点", OVERSTOCK="现货超储", DEAD_STOCK="零需求呆库存")
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {markdown_id(a['id'])} {a['code']} {labels[a['code']]}")
    if not report["alerts"]:
        lines.append("无预警。")
    for r in report["skus"]:
        lines += ["", f"## {markdown_id(r['id'])} · {r['box']}", "",
                  f"年耗用额 {r['annual_value']} 元，累计占比 "
                  + (r["cumulative_pct"] + "%" if r["cumulative_pct"] else "无")
                  + f"，CV {r['cv'] or '无'}。",
                  "", f"日均需求 {r['daily_mean']}，服务水平 {r['service_pct']}%（Z={r['z']}），"
                  f"安全库存 {r['safety_stock']}，再订货点 {r['rop']}，库存位置 {r['position']}。",
                  "", f"EOQ {r['eoq']}，建议批量 **{r['best']['quantity']}**，"
                  f"异常现货 {r['excess_qty']}，占资 {r['tied_capital']} 元。", "",
                  "|起订量|单价|批量|年订货次数|周期库存|采购费|订货费|持有费|年总成本（元）|",
                  "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        lines.extend("|" + "|".join(c.values()) + "|" for c in r["candidates"])
    return "\n".join(lines)


def parse_numeric(token):
    return number(token, "JSON")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="缺货风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_numeric,
            parse_int=parse_numeric, parse_constant=parse_numeric, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
