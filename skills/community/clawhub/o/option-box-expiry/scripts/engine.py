#!/usr/bin/env python3
"""期权盒式组合到期损益核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "期权盒式组合到期损益核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，须人工复核，不构成最终审计结论或投资建议。"
ZERO = D("0")
ONE = D("1")
# 行权价字段、买卖方向、看涨/看跌方向、中文名称
LEGS = {
    "long_low_call": ("low", ONE, ONE, "买入低执行价看涨"),
    "short_high_call": ("high", -ONE, ONE, "卖出高执行价看涨"),
    "long_high_put": ("high", ONE, -ONE, "买入高执行价看跌"),
    "short_low_put": ("low", -ONE, -ONE, "卖出低执行价看跌"),
}


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{field} 超出十进制范围")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{field} 仅接受普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{field} 不得为负")
    return n or ZERO


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token, "JSON 数字")


def reject_constant(token):
    raise ValueError("不接受非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("对象须恰好包含 " + ", ".join(keys))


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return plain(n.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def check_box(box, seen):
    keys = ("low", "high", "spot", "multiplier", "fees")
    fields(box, ("id", "legs", *keys))
    ident = box["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident):
        raise ValueError("id 须为 1 至 64 位字母、数字、下划线或短横线")
    if ident in seen:
        raise ValueError("组合 id 重复")
    seen.add(ident)
    values = {k: number(box[k], k) for k in keys}
    low, high, spot, mult, fees = (values[k] for k in keys)
    if not low or not high or not mult or mult != mult.to_integral_value():
        raise ValueError("行权价须为正，乘数须为正整数")
    fields(box["legs"], LEGS)
    legs = {}
    dates = set()
    cost = ZERO
    for key, (_, side, _, _) in LEGS.items():
        leg = box["legs"][key]
        fields(leg, ("premium", "expiry"))
        expiry = leg["expiry"]
        if not isinstance(expiry, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", expiry):
            raise ValueError("expiry 须为 YYYY-MM-DD")
        dates.add(date.fromisoformat(expiry))
        premium = side * number(leg["premium"], "premium")
        cost += premium
        legs[key] = dict(expiry=expiry, signed_premium=plain(premium))

    alerts = []
    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    result = dict(id=ident, **{k: plain(v) for k, v in values.items()},
                  legs=legs, alerts=alerts, settlement=None)
    if low >= high:
        critical("STRIKE_ORDER", "低行权价必须小于高行权价")
    if len(dates) != 1:
        critical("MIXED_EXPIRIES", "四腿到期日不一致")
    if alerts:
        return result

    total = ZERO
    for key, (strike, side, direction, _) in LEGS.items():
        intrinsic = side * max(direction * (spot - values[strike]), ZERO)
        legs[key]["signed_intrinsic"] = plain(intrinsic)
        total += intrinsic
    width = high - low
    if total != width:
        critical("WIDTH_MISMATCH", "带符号内在价值合计与行权价差不符")
        return result
    payout, entry = total * mult, cost * mult
    result["settlement"] = dict(width=plain(width), intrinsic_sum=plain(total),
                                unit_cost=plain(cost), payout=money(payout),
                                entry_cost=money(entry), net_pnl=money(payout - entry - fees))
    return result


def calculate(data):
    fields(data, ("boxes",))
    if not isinstance(data["boxes"], list) or not data["boxes"]:
        raise ValueError("boxes 须为非空数组")
    seen = set()
    with localcontext() as ctx:
        # 四腿求和、乘以 30 位整数再扣费，保留所有小数直至输出。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        boxes = [check_box(box, seen) for box in data["boxes"]]
    return dict(policy=POLICY, disclaimer=NOTICE, boxes=boxes)


def build_demo_data():
    def sample(ident, last_date):
        legs = {key: dict(premium=p, expiry="2028-06-16")
                for key, p in zip(LEGS, ("7.2", "1.8", "5.6", "1.2"))}
        legs["short_low_put"]["expiry"] = last_date
        return dict(id=ident, low=100, high=110, spot=106, multiplier=100, fees=3, legs=legs)
    return dict(boxes=[sample("BOX-A", "2028-06-16"), sample("BOX-B", "2028-07-21")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"政策参数标记为 {report['policy']}。"]
    for b in report["boxes"]:
        lines += ["", f"## 组合 `{b['id']}`", "",
                  f"行权价 {b['low']} / {b['high']}，到期标的价 {b['spot']}，"
                  f"乘数 {b['multiplier']}，总费用 {b['fees']}。", "",
                  "|持仓|到期日|单位权利金成本|单位内在价值（带符号）|", "|---|---|---:|---:|"]
        for key, leg in b["legs"].items():
            lines.append(f"|{LEGS[key][3]}|{leg['expiry']}|{leg['signed_premium']}|"
                         f"{leg.get('signed_intrinsic', '—')}|")
        lines.append("")
        for a in b["alerts"]:
            lines.append(f"- **{a['level']}** `{a['code']}` {a['message']}")
        s = b["settlement"]
        if s is None:
            lines += ["", "暂停损益测算。"]
        else:
            lines += [f"核验通过，单位内在价值合计 {s['intrinsic_sum']} 等于行权价差 {s['width']}。",
                      "", f"单位净成本 {s['unit_cost']}，到期给付 {s['payout']}，"
                      f"开仓净成本 {s['entry_cost']}，**到期净损益 {s['net_pnl']}**。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(b["alerts"] for b in report["boxes"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
