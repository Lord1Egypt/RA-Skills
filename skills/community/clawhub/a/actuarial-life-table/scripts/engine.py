#!/usr/bin/env python3
"""生命表生存年金现值核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "生命表生存年金现值核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计或精算结论，须人工复核。"
ZERO, ONE = D("0"), D("1")
MAX_AGE = D("150")
CENT = D("0.01")
PROB = D("0.000000000001")


def plain_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 30 位，小数部分最多 12 位")
    value = D(token)
    return value if value else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(source):
    return json.loads(source, parse_int=plain_number, parse_float=plain_number,
                      parse_constant=plain_number, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError(f"{field} 非有限数或超出精度限制")
        return value if value else ZERO
    return plain_number(str(value))


def age_count(value, field):
    n = number(value, field)
    if n != n.to_integral_value() or not ZERO <= n <= MAX_AGE:
        raise ValueError(f"{field} 必须为 0 至 150 的整数")
    return int(n)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def fixed(value, unit):
    return format(value.quantize(unit, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # 150 次连乘，每个折现基数最多 43 位，另留给付和除法保护位。
        ctx.prec = 6600
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "start_age term annual_benefit discount_rate mortality")
    start = age_count(data["start_age"], "start_age")
    term = age_count(data["term"], "term")
    if not term or D(start) + D(term) > MAX_AGE:
        raise ValueError("期限须为正，期末年龄不得超过 150")
    benefit = number(data["annual_benefit"], "annual_benefit")
    rate = number(data["discount_rate"], "discount_rate")
    if benefit < ZERO or rate <= -ONE:
        raise ValueError("给付须非负，年折现率须大于 -1")
    table = data["mortality"]
    if not isinstance(table, list):
        raise ValueError("mortality 必须为数组")
    rates = {}
    previous = None
    for item in table:
        fields(item, "age qx")
        age = age_count(item["age"], "age")
        if age in rates:
            raise ValueError("死亡率年龄重复")
        if previous is not None and age < previous:
            raise ValueError("死亡率须按年龄递增排列")
        qx = number(item["qx"], "qx")
        if not ZERO <= qx <= ONE:
            raise ValueError("qx 须在 [0,1] 内")
        rates[age] = qx
        previous = age

    alerts, rows = [], []
    survival = denominator = ONE
    numerator = ZERO
    base = ONE + rate
    for t in range(term):
        if t:
            denominator *= base
        age = int(D(start) + D(t))
        qx = rates.get(age)
        if qx is None:
            final = t == term - 1
            alerts.append(dict(level="WARNING" if final else "CRITICAL",
                               code="MISSING_AGE", age=age,
                               message="缺少末年死亡率，期末生存率未知" if final
                               else "缺少死亡率，暂停核定总现值"))
        if survival is None:
            payment_pv = None
        else:
            # 精确通分累加，禁止用已舍入的分期现值汇总。
            weighted = benefit * survival
            numerator = numerator * base + weighted
            payment_pv = fixed(weighted / denominator, CENT)
        rows.append(dict(year=t + 1, age=age,
                         qx=None if qx is None else format(qx, "f"),
                         survival=None if survival is None else fixed(survival, PROB),
                         payment_pv=payment_pv))
        survival = None if survival is None or qx is None else survival * (ONE - qx)
    blocked = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start_age=start,
                term=term, annual_benefit=format(benefit, "f"), discount_rate=format(rate, "f"),
                rows=rows, alerts=alerts,
                end_survival=None if survival is None else fixed(survival, PROB),
                present_value=None if blocked else fixed(numerator / denominator, CENT))


def build_demo_data():
    return dict(start_age=60, term=5, annual_benefit="12000", discount_rate="0.03",
                mortality=[dict(age=60, qx="0.006"), dict(age=61, qx="0.007"),
                           dict(age=63, qx="0.009")])


def render_markdown(report):
    r = report
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"起始年龄 {r['start_age']} 岁，期限 {r['term']} 年，年初给付 "
             f"{r['annual_benefit']} 元，年折现率 {r['discount_rate']}（小数）。",
             "", "## 核算结果", "",
             f"总现值（元） **{r['present_value'] or '待补表'}**",
             "", f"期末生存率 {r['end_survival'] or '未知'}", "",
             "## 逐年明细", "", "|年度|年龄|条件死亡率|年初生存率|给付现值（元）|",
             "|---:|---:|---:|---:|---:|"]
    for row in r["rows"]:
        lines.append("|" + "|".join("—" if v is None else str(v) for v in row.values()) + "|")
    lines += ["", "## 复核提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['age']} 岁，{a['message']}。")
    if not r["alerts"]:
        lines.append("无缺龄。")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重缺龄时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["present_value"] is None else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
