#!/usr/bin/env python3
"""固定单价下的整件装运与跟单结算容差核验。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, ROUND_CEILING, ROUND_FLOOR, localcontext
from pathlib import Path

TITLE = "跟单结算数量金额容差核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，不构成最终审计或付款依据。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
RATES = ("qty_minus_pct", "qty_plus_pct", "value_minus_pct", "value_plus_pct")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def numeric_token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    # 保留原始精度，同时避免将数字型批号误作字符串。
    if len(raw) > 44:
        raise ValueError("数字过长")
    return D(raw)


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=numeric_token,
                      parse_int=numeric_token, parse_constant=numeric_token,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("字段必须恰为 " + ", ".join(keys))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        raw = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 格式无效，整数最多30位，小数最多12位")
    n = D(raw)
    return n if n else ZERO


def units(value, key):
    n = number(value, key)
    if n <= ZERO or n != n.to_integral_value():
        raise ValueError(f"{key} 须为正整数")
    return n.to_integral_value()


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def band(base, minus, plus):
    return base * (HUNDRED - minus) / HUNDRED, base * (HUNDRED + plus) / HUNDRED


def calculate(data):
    with localcontext() as ctx:
        # 两个30位整数相乘，再计入单价及百分比小数位、批次累计和除法余量。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, ("contract_units", "unit_price", *RATES, "credit_cap", "lots"))
    qty = units(data["contract_units"], "contract_units")
    price = number(data["unit_price"], "unit_price")
    cap = number(data["credit_cap"], "credit_cap")
    if price <= ZERO or cap <= ZERO:
        raise ValueError("单价和信用额度必须为正")
    rates = [number(data[k], k) for k in RATES]
    if any(n < ZERO or n > HUNDRED for n in rates):
        raise ValueError("容差百分数须在 0 至 100 之间")

    q_min, q_max = band(qty, *rates[:2])
    v_min, v_max = band(qty * price, *rates[2:])
    capped = min(cap, v_max)
    if capped < v_min:
        raise ValueError("信用额度低于金额下限")
    # 用商和余数求精确整件边界，金额展示舍入不参与判断。
    lower, remainder = divmod(v_min, price)
    if remainder:
        lower += ONE
    upper = capped // price
    low = max(ONE, q_min.to_integral_value(rounding=ROUND_CEILING), lower)
    high = min(q_max.to_integral_value(rounding=ROUND_FLOOR), upper)
    if low > high:
        raise ValueError("数量、金额与信用额度无可行整件交集")

    lots = data["lots"]
    if not isinstance(lots, list) or not 1 <= len(lots) <= 10000:
        raise ValueError("lots 须含 1 至 10000 批")
    seen = set()
    total = ZERO
    for lot in lots:
        fields(lot, ("id", "units"))
        ident = lot["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", ident):
            raise ValueError("批号格式无效")
        if ident in seen:
            raise ValueError("批号重复")
        seen.add(ident)
        last = units(lot["units"], "lots.units")
        total += last

    earlier = total - last
    final_min, final_max = max(ONE, low - earlier), high - earlier
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if capped < v_max:
        alert("WARNING", "CAP_LIMIT", "信用额度收紧了金额上限。")
    if final_max < final_min:
        alert("CRITICAL", "NO_ROOM", "前批已用尽或超过上限，无法追加正整件尾批。")
        final_band = None
    else:
        final_band = [plain(final_min), plain(final_max)]
    if total < low:
        alert("CRITICAL", "SHORT", f"累计数量距可行下限还差 {plain(low-total)} 件。")
    if total > high:
        alert("CRITICAL", "EXCESS", f"累计数量超出可行上限 {plain(total-high)} 件。")

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                contract_units=plain(qty), unit_price=plain(price), credit_cap=plain(cap),
                tolerances={k: plain(v) for k, v in zip(RATES, rates)},
                contract_value=money(qty * price), quantity_band=[plain(q_min), plain(q_max)],
                value_band=[money(v_min), money(v_max)], capped_band=[money(v_min), money(capped)],
                value_units=[plain(lower), plain(upper)], feasible_units=[plain(low), plain(high)],
                earlier_units=plain(earlier), earlier_value=money(earlier * price),
                final_id=ident, final_band=final_band, final_units=plain(last),
                total_units=plain(total), total_value=money(total * price), alerts=alerts)


def build_demo_data():
    return dict(contract_units=1000, unit_price="12.50", qty_minus_pct=5, qty_plus_pct=8,
                value_minus_pct=3, value_plus_pct=6, credit_cap=12800,
                lots=[dict(id="A", units=600), dict(id="B", units=425)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"容差与额度均为{POLICY}。{NOTICE}", "",
             f"合同 {r['contract_units']} 件，固定单价 {r['unit_price']}，"
             f"合同金额 {r['contract_value']}，信用额度 {r['credit_cap']}。",
             "金额展示保留两位，按未舍入值核验。", "", "## 区间推导", "",
             "|项目|下限|上限|", "|---|---:|---:|"]
    for key, label in (("quantity_band", "数量容差"), ("value_band", "金额容差"),
                       ("capped_band", "额度约束后金额"), ("value_units", "金额折算整件"),
                       ("feasible_units", "累计可行件数"), ("final_band", "尾批可行件数")):
        lo, hi = r[key] or ("无解", "无解")
        lines.append(f"|{label}|{lo}|{hi}|")
    lines += ["", "## 尾批核验", "",
              f"前批共 {r['earlier_units']} 件，已用 {r['earlier_value']}。"
              f"尾批 `{r['final_id']}` 计划 {r['final_units']} 件，"
              f"累计 {r['total_units']} 件，金额 {r['total_value']}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("计划在可行区间内，无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
