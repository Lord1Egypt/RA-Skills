#!/usr/bin/env python3
"""平台退货滞后准备金估算。"""

import argparse
import json
import re
import sys
from bisect import bisect_right
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "平台退货滞后准备金估算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助估算，不构成最终审计结论或入账依据。"
ZERO, ONE = D("0"), D("1")


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 须为普通十进制数")
    token = str(value)
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        token = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{key} 不能为负")
    return n or ZERO


def raw_number(token):
    if "e" in token.lower():
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段必须为 {names}")


def rows(data, key):
    items = data[key]
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 须为非空数组")
    return items


def identifier(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or not value.isprintable()):
        raise ValueError("标识须为非空可打印文本，首尾不能有空格")
    return value


def day(value):
    n = number(value, "天数")
    if n != n.to_integral_value():
        raise ValueError("天数须为整数")
    return n.to_integral_value()


def fraction(value, key):
    n = number(value, key)
    if n > ONE:
        raise ValueError(f"{key} 不能超过 1")
    return n


def fixed(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def plain(n):
    return format(n.normalize(), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "return_mass orders")
    days, cumulative = [], [ZERO]
    for item in rows(data, "return_mass"):
        fields(item, "day mass")
        d = day(item["day"])
        if days and d <= days[-1]:
            raise ValueError("首退日须严格递增")
        days.append(d)
        cumulative.append(cumulative[-1] + fraction(item["mass"], "mass"))
        if cumulative[-1] > ONE:
            raise ValueError("无条件首退概率之和超过 1")

    details, alerts, seen = [], [], set()
    merchants = {}
    for item in rows(data, "orders"):
        fields(item, "order_id merchant_id value age refund_fraction")
        oid = identifier(item["order_id"])
        mid = identifier(item["merchant_id"])
        if oid in seen:
            raise ValueError("order_id 重复")
        seen.add(oid)
        age = day(item["age"])
        value = number(item["value"], "value")
        share = fraction(item["refund_fraction"], "refund_fraction")
        refundable = value * share
        past = cumulative[bisect_right(days, age)]
        survival = ONE - past
        remaining = cumulative[-1] - past
        row = dict(order_id=oid, merchant_id=mid, age=plain(age),
                   refundable=fixed(refundable), cumulative_mass=plain(past),
                   survival=plain(survival), remaining_mass=plain(remaining),
                   expired=age >= days[-1], probability=None, reserve=None)
        details.append(row)
        if not survival:
            alerts.append(dict(level="CRITICAL", code="IMPOSSIBLE_SURVIVOR",
                               order_id=oid, message="存活概率为零，与订单未退状态冲突"))
            continue
        row["probability"] = fixed(remaining / survival, "0.00000001")
        # Preserve the numerator until division, including at half-cent ties.
        numerator = refundable * remaining
        row["reserve"] = fixed(numerator / survival)
        merchants.setdefault(mid, []).append((numerator, survival))

    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  window_day=plain(days[-1]), total_mass=plain(cumulative[-1]),
                  orders=details, alerts=alerts, merchants=None, total_reserve=None)
    if not alerts:
        report["merchants"] = [
            dict(merchant_id=mid, reserve=aggregate(terms))
            for mid, terms in merchants.items()
        ]
        report["total_reserve"] = aggregate(
            term for terms in merchants.values() for term in terms)
    return report


def aggregate(terms):
    # Group equal denominators. Recheck near a rounding boundary using
    # exact cross-products so repeating quotients cannot lose a half cent.
    grouped = {}
    for num, den in terms:
        if num:
            grouped[den] = grouped.get(den, ZERO) + num
    estimate = sum((num / den for den, num in grouped.items()), ZERO)
    if abs(estimate % D("0.01") - D("0.005")) > D("1E-40"):
        return fixed(estimate)
    with localcontext() as ctx:
        ctx.prec = 128 + 18 * len(grouped)
        top, bottom = ZERO, ONE
        for den, num in grouped.items():
            top, bottom = top * den + num * bottom, bottom * den
        return fixed(top / bottom)


def build_demo_data():
    return dict(return_mass=[dict(day=1, mass="0.2"), dict(day=7, mass="0.8")],
                orders=[dict(order_id="A", merchant_id="M", value=120, age=1,
                             refund_fraction="0.75"),
                        dict(order_id="B", merchant_id="N", value=80, age=7,
                             refund_fraction=1)])


def cell(text):
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", text)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"窗口末日 {r['window_day']}，总首退概率 {r['total_mass']}。参数均为{POLICY}。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} 订单 {cell(a['order_id'])}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 未退订单明细（元）", "",
              "|订单|商户|日龄|可退额|累计首退|存活|剩余首退|到期|条件概率|准备金|",
              "|---|---|---:|---:|---:|---:|---:|---|---:|---:|"]
    for o in r["orders"]:
        cells = [cell(o["order_id"]), cell(o["merchant_id"]), o["age"], o["refundable"],
                 o["cumulative_mass"], o["survival"], o["remaining_mass"],
                 "是" if o["expired"] else "否", o["probability"] or "冲突", o["reserve"] or "冲突"]
        lines.append("|" + "|".join(cells) + "|")
    lines += ["", "## 商户准备金（元）", ""]
    if r["alerts"]:
        lines.append("存在冲突，暂停全部汇总。")
    else:
        lines += ["|商户|准备金|", "|---|---:|"]
        for m in r["merchants"]:
            lines.append(f"|{cell(m['merchant_id'])}|{m['reserve']}|")
        lines += ["", f"合计 {r['total_reserve']} 元。"]
    return "\n".join(lines)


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
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
