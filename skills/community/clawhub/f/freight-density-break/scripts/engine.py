#!/usr/bin/env python3
"""货运等级密度断点核费。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "货运等级密度断点核费"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核费，不构成最终审计结论。"
ZERO = D("0")
CENT = D("0.01")
CUBE = D("1728")
HUNDRED = D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(items, key):
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 必须为非空数组")
    return items


def identifier(value, seen):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", value):
        raise ValueError("标识符格式无效")
    if value in seen:
        raise ValueError("标识符重复")
    seen.add(value)
    return value


def number(value, key, *, positive=False, places=12):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(rf"-?[0-9]{{1,24}}(?:\.[0-9]{{1,{places}}})?", raw):
        raise ValueError(f"{key} 需要普通十进制，整数最多24位，小数最多{places}位")
    n = D(raw)
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 必须为{'正数' if positive else '非负数'}")
    return n or ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("不接受科学计数法")
    # Preserve the distinction between numeric tokens and string identifiers.
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("JSON 数值无效或超出精度范围")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def display(n):
    # Keep small positive measurements visible even below 10^-12.
    return plain(n.quantize(D(1).scaleb(min(-12, n.adjusted() - 11))))


def aggregate(pieces):
    seen = set()
    count = weight = inches = ZERO
    for p in rows(pieces, "pieces"):
        fields(p, "id count length_in width_in height_in unit_lb")
        identifier(p["id"], seen)
        qty = number(p["count"], "count", positive=True)
        if qty != qty.to_integral_value():
            raise ValueError("count 必须为正整数")
        length, width, height, lb = (
            number(p[k], k, positive=True)
            for k in ("length_in", "width_in", "height_in", "unit_lb")
        )
        count += qty
        weight += qty * lb
        inches += qty * length * width * height
    return count, weight, inches


def intervals(items, key, extra):
    items = rows(items, key)
    expected = ZERO
    for i, row in enumerate(items):
        fields(row, "lower upper " + extra)
        low = number(row["lower"], "lower")
        if low != expected:
            raise ValueError(f"{key} 必须从零起，连续有序且不重叠")
        if i == len(items) - 1:
            if row["upper"] is not None:
                raise ValueError(f"{key} 末档 upper 必须为 null")
        else:
            expected = number(row["upper"], "upper")
            if expected <= low:
                raise ValueError(f"{key} 区间必须递增")
        yield low, row


def tariff(bands, weight, inches):
    seen = set()
    for low, band in intervals(bands, "bands", "class_id breaks"):
        name = identifier(band["class_id"], seen)
        rates = [(start, number(row["rate"], "rate", positive=True))
                 for start, row in intervals(band["breaks"], "breaks", "rate")]
        # Compare before division, including for repeating cubic-foot values.
        if weight * CUBE >= low * inches:
            selected = name, low, rates
    return selected


def price(weight, rates, minimum):
    options = []
    for start, rate in rates:
        if start <= weight:
            actual_rate = rate
        else:
            options.append((start, rate))
    options.insert(0, (weight, actual_rate))
    candidates = []
    for billed, rate in options:
        cwt = billed / HUNDRED
        base = money(cwt * rate)
        candidates.append(dict(billed_lb=plain(billed), cwt=plain(cwt), rate=plain(rate),
                               base=format(base, "f"), charge=format(max(minimum, base), "f")))
    return candidates


def calculate(data):
    with localcontext() as ctx:
        # Five factors of at most 36 digits plus room for aggregation.
        ctx.prec = 224
        ctx.rounding = ROUND_HALF_UP
        fields(data, "pieces bands minimum", "invoice")
        count, weight, inches = aggregate(data["pieces"])
        name, low, rates = tariff(data["bands"], weight, inches)
        minimum = money(number(data["minimum"], "minimum", places=2))
        candidates = price(weight, rates, minimum)
        best = min(candidates, key=lambda c: (D(c["charge"]), D(c["billed_lb"])))
        alerts = []
        invoice = None
        if "invoice" in data:
            invoice = format(money(number(data["invoice"], "invoice", places=2)), "f")
            if invoice != best["charge"]:
                alerts.append(dict(level="CRITICAL", code="INVOICE_CONFLICT",
                                   message=f"账单 {invoice} 与最优费用 {best['charge']} 不一致"))
        return dict(policy=POLICY, disclaimer=NOTICE, count=plain(count), weight_lb=plain(weight),
                    volume_ft3=display(inches / CUBE),
                    density_pcf=display(weight * CUBE / inches),
                    class_id=name, lower_pcf=plain(low), minimum=format(minimum, "f"),
                    candidates=candidates, best=best, invoice=invoice, alerts=alerts)


def build_demo_data():
    return dict(
        pieces=[dict(id="P1", count=2, length_in=48, width_in=36, height_in=24, unit_lb=240)],
        bands=[
            dict(class_id="A", lower=0, upper=10,
                 breaks=[dict(lower=0, upper=None, rate=32)]),
            dict(class_id="B", lower=10, upper=None, breaks=[
                dict(lower=0, upper=500, rate=25),
                dict(lower=500, upper=1000, rate=20),
                dict(lower=1000, upper=None, rate=12)])],
        minimum=105, invoice=120)


def render_markdown(r):
    best = r["best"]
    lines = [f"# {TITLE}", "", f"分档、费率与最低收费均为{r['policy']}。{r['disclaimer']}",
             "", "## 汇总与判档", "",
             f"{r['count']} 件，共 {r['weight_lb']} lb，约 {r['volume_ft3']} ft³，"
             f"密度约 {r['density_pcf']} lb/ft³。",
             f"等级 `{r['class_id']}`，密度下限 {r['lower_pcf']} lb/ft³，最低收费 {r['minimum']}。",
             "", "## 断点比价", "",
             "|计费磅数|百磅数|每百磅费率|原费|保底后费用|", "|---:|---:|---:|---:|---:|"]
    for c in r["candidates"]:
        lines.append(f"|{c['billed_lb']}|{c['cwt']}|{c['rate']}|{c['base']}|{c['charge']}|")
    lines += ["", f"最优计费重量 **{best['billed_lb']} lb**，费用 **{best['charge']}**。",
              "", "## 账单核对", ""]
    if r["alerts"]:
        lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    else:
        lines.append("未提供账单。" if r["invoice"] is None else f"账单 {r['invoice']} 与最优费用一致。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="账单冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
