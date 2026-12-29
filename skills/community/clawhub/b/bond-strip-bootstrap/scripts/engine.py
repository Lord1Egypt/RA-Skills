#!/usr/bin/env python3
"""债券即期折现因子剥离。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import groupby
from pathlib import Path

TITLE = "债券即期折现因子剥离"
ZERO = D(0)
MESSAGES = {
    "MISSING_NODE": "缺少可用的前期节点",
    "NONPOSITIVE_FACTOR": "候选因子非正",
    "FACTOR_CONFLICT": "同日候选因子冲突",
    "DISPLAY_ZERO": "正因子在输出精度下显示为零",
}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("金额须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 20 or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("金额超出范围")
        value = format(value, "f")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,19})(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError("金额格式错误，最多20位整数、12位小数")
    return D(value) or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def rows(items, limit):
    if not isinstance(items, list) or not 1 <= len(items) <= limit:
        raise ValueError(f"数组长度须在 1 至 {limit} 之间")
    return items


def validate(data):
    fields(data, "valuation_date instruments")
    base = day(data["valuation_date"])
    seen = set()
    bonds = []
    for item in rows(data["instruments"], 100):
        fields(item, "id dirty_price cashflows")
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", key) or key in seen:
            raise ValueError("债券标识无效或重复")
        seen.add(key)
        price = number(item["dirty_price"])
        if price <= ZERO:
            raise ValueError("全价须为正")
        prev = base
        flows = []
        for row in rows(item["cashflows"], 1000):
            fields(row, "date amount")
            when, amount = day(row["date"]), number(row["amount"])
            if when <= prev or amount <= ZERO:
                raise ValueError("现金流须为正，日期须晚于估值日并严格递增")
            flows.append((when, amount))
            prev = when
        bonds.append((prev, key, price, flows))
    return sorted(bonds)


def show(value):
    rounded = value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    bonds = validate(data)
    with localcontext() as ctx:
        # 至多100个末期金额连乘，每项至多32位，另留交叉乘积、求和和输出保护位。
        ctx.prec = 3600
        ctx.rounding = ROUND_HALF_UP
        return bootstrap(data["valuation_date"], bonds)


def bootstrap(base, bonds):
    alerts, results, nodes = [], [], []
    # 已解因子共用分母，推迟除法，避免循环小数导致虚假冲突或残值符号变化。
    numerators = {}
    denominator = D(1)

    def alert(code, key, when):
        level = "WARNING" if code == "DISPLAY_ZERO" else "CRITICAL"
        alerts.append(dict(level=level, code=code, id=key, date=when, message=MESSAGES[code]))

    for maturity, group in groupby(bonds, key=lambda bond: bond[0]):
        candidates = []
        for _, key, price, flows in group:
            result = dict(id=key, final_date=maturity, dirty_price=show(price),
                          earlier_pv=None, residual=None, candidate_factor=None,
                          repriced=None, difference=None)
            results.append(result)
            missing = [t for t, _ in flows[:-1] if t not in numerators]
            if missing:
                for t in missing:
                    alert("MISSING_NODE", key, t)
                continue
            earlier = sum((amount * numerators[t] for t, amount in flows[:-1]), ZERO)
            residual = price * denominator - earlier
            final = flows[-1][1]
            factor = residual / (denominator * final)
            result.update(earlier_pv=show(earlier / denominator),
                          residual=show(residual / denominator), candidate_factor=show(factor))
            if residual <= ZERO:
                alert("NONPOSITIVE_FACTOR", key, maturity)
            elif show(factor) == "0":
                alert("DISPLAY_ZERO", key, maturity)
            candidates.append((result, residual, final, flows, price))

        if not candidates:
            continue
        first, num, multiplier, _, _ = candidates[0]
        if any(n * multiplier != num * m for _, n, m, _, _ in candidates):
            for result, *_ in candidates:
                alert("FACTOR_CONFLICT", result["id"], maturity)
            continue
        if num <= ZERO:
            continue
        denominator *= multiplier
        numerators = {t: n * multiplier for t, n in numerators.items()}
        numerators[maturity] = num
        nodes.append(dict(date=maturity, factor=first["candidate_factor"]))
        for result, _, _, flows, price in candidates:
            pv = sum((amount * numerators[t] for t, amount in flows), ZERO)
            result.update(repriced=show(pv / denominator),
                          difference=show((pv - price * denominator) / denominator))
    return dict(valuation_date=base, policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅供辅助测算，不构成最终审计结论或投资建议。",
                nodes=nodes, instruments=results, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"估值日 {report['valuation_date']}　{report['policy']}",
             report["disclaimer"], "", "## 有效节点", "", "|日期|折现因子|", "|---|---:|"]
    for node in report["nodes"]:
        lines.append(f"|{node['date']}|{node['factor']}|")
    lines += ["", "## 逐券复价", "", "|标识|末期日|全价|前期现值|残值|候选因子|复价|差额|",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in report["instruments"]:
        lines.append("|" + "|".join(v if v is not None else "—" for v in row.values()) + "|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['id']} {a['date']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    a, b, c = "2027-01-01", "2028-01-01", "2029-01-01"

    def bond(key, price, *flows):
        return dict(id=key, dirty_price=price,
                    cashflows=[dict(date=t, amount=x) for t, x in flows])

    return dict(valuation_date="2026-01-01", instruments=[
        bond("B", "99.25", (a, 5), (b, 105)), bond("A", 95, (a, 100)),
        bond("C", 4, (a, 5), (c, 105)),
        bond("D", 99, (c, 5), ("2030-01-01", 105))])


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
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
