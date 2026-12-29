#!/usr/bin/env python3
"""设定受益计划义务变动复核。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "设定受益计划义务变动复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供底稿辅助复核，须经专业人员复核，不构成最终审计或精算结论。"
ZERO = D("0")
CENT = D("0.01")
LABELS = {
    "opening_dbo": "期初义务", "service_cost": "服务成本", "interest_cost": "利息成本",
    "benefits_paid": "已付福利（减项）", "amendments": "计划修改（带符号）",
    "before_remeasurement": "重新计量前义务", "known_remeasurement": "已解释重新计量",
    "closing_dbo": "账面期末义务", "unexplained": "未解释重新计量",
    "present_value": "现金流折现合计", "pv_gap": "现值减账面义务",
    "closing_assets": "期末计划资产", "calculated_deficit": "账面义务减资产",
    "reported_deficit": "列报缺口", "deficit_gap": "计算缺口减列报缺口",
}
INPUTS = ("opening_dbo service_cost interest_cost benefits_paid amendments "
          "closing_dbo closing_assets reported_deficit")
SIGNED = {"interest_cost", "amendments", "known_remeasurement", "reported_deficit"}


def token(raw):
    if "e" in raw or "E" in raw or len(raw) > 40:
        raise ValueError("禁止科学计数法或过长数字")
    value = D(raw)
    if not value.is_finite():
        raise ValueError("数字必须有限")
    return value


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 键重复")
        result[key] = value
    return result


def loads(source):
    return json.loads(source, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(raw, key):
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    s = str(raw) if not isinstance(raw, D) else format(raw, "f")
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", s):
        raise ValueError(f"{key} 数字格式错误")
    n = D(s)
    if key == "years":
        if not D("1") <= n <= D("150") or n != n.to_integral_value():
            raise ValueError("years 须为 1 至 150 的整数")
    elif key == "rate_pct":
        if not D("-10") <= n <= D("100"):
            raise ValueError("rate_pct 超出支持范围")
    elif (n < ZERO and key not in SIGNED) or n != n.quantize(CENT):
        raise ValueError(f"{key} 金额符号错误或精度小于分")
    return n.normalize() if n else ZERO


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, ".2f")


def rounded_pv(numerator, denominator):
    # For nonnegative PV, the exact thousandths digit decides HALF_UP to cents.
    mills = (numerator * 1000) // denominator
    return mills.scaleb(-3).quantize(CENT, rounding=ROUND_HALF_UP)


def discount(curve, flows):
    rates = {}
    previous = ZERO
    for point in curve:
        fields(point, "years rate_pct")
        year = number(point["years"], "years")
        if year <= previous:
            raise ValueError("曲线期限须严格递增")
        previous = year
        rates[year] = number(point["rate_pct"], "rate_pct")

    # Each annual factor has at most 15 digits (12 rate decimals plus percent
    # scaling and one integer digit). Reserve room for their exact product.
    with localcontext() as ctx:
        ctx.prec += 15 * sum(map(int, rates))
        factors = {y: (1 + rate / 100) ** y for y, rate in rates.items()}
        return discount_flows(rates, factors, flows)


def discount_flows(rates, factors, flows):
    previous = ZERO
    subtotals = {}
    rows = []
    seen = set()
    for row in flows:
        fields(row, "id years amount")
        code = row["id"]
        if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", code):
            raise ValueError("现金流 id 格式错误")
        if code in seen:
            raise ValueError("现金流 id 重复")
        seen.add(code)
        year = number(row["years"], "years")
        if year < previous or year not in rates:
            raise ValueError("现金流期限倒序或缺少匹配曲线点")
        previous = year
        amount = number(row["amount"], "amount")
        rate = rates[year]
        pv = rounded_pv(amount, factors[year])
        subtotals[year] = subtotals.get(year, ZERO) + amount
        rows.append(dict(id=code, years=int(year), amount=money(amount),
                         rate_pct=format(rate, "f"), pv=money(pv)))

    # Add exact ratios by year, without dividing or rounding the subtotals.
    numerator, denominator = ZERO, D("1")
    for year, amount in subtotals.items():
        factor = factors[year]
        numerator = numerator * factor + amount * denominator
        denominator *= factor
    return rows, rounded_pv(numerator, denominator)


def calculate(data):
    with localcontext(Context(prec=96, rounding=ROUND_HALF_UP)):
        fields(data, INPUTS + " curve cash_flows", "known_remeasurement tolerance")
        for key, limit in (("curve", 150), ("cash_flows", 10000)):
            if not isinstance(data[key], list) or not 1 <= len(data[key]) <= limit:
                raise ValueError(f"{key} 须含 1 至 {limit} 条记录")
        values = {k: number(data[k], k) for k in INPUTS.split()}
        values["known_remeasurement"] = number(data.get("known_remeasurement", 0),
                                               "known_remeasurement")
        tolerance = number(data.get("tolerance", 0), "tolerance")
        rows, total = discount(data["curve"], data["cash_flows"])
        base = (values["opening_dbo"] + values["service_cost"] + values["interest_cost"]
                - values["benefits_paid"] + values["amendments"])
        if base < ZERO:
            raise ValueError("重新计量前义务不可为负")
        closing = values["closing_dbo"]
        deficit = closing - values["closing_assets"]
        values.update(before_remeasurement=base, present_value=total,
                      unexplained=closing - base - values["known_remeasurement"],
                      pv_gap=total - closing, calculated_deficit=deficit,
                      deficit_gap=deficit - values["reported_deficit"])
        alerts = []
        for key in ("unexplained", "pv_gap", "deficit_gap"):
            gap = values[key]
            if gap:
                alerts.append(dict(field=key, difference=money(gap),
                                   severity="CRITICAL" if abs(gap) > tolerance else "WARN"))
        status = "CRITICAL" if any(a["severity"] == "CRITICAL" for a in alerts) else (
            "WARN" if alerts else "OK")
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tolerance=money(tolerance),
                    status=status, cash_flows=rows, summary={k: money(values[k]) for k in LABELS},
                    alerts=alerts)


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"复核状态 **{report['status']}**",
             f"规则及差额容限 {report['tolerance']}（{POLICY}）", "", "## 差异提示", ""]
    for a in report["alerts"]:
        lines.append(f"- {a['severity']} · {LABELS[a['field']]} {a['difference']}")
    if not report["alerts"]:
        lines.append("三项差额均为零。")
    lines.extend(["", "## 义务变动与资金缺口", "", "|项目|金额|", "|---|---:|"])
    lines.extend(f"|{LABELS[k]}|{v}|" for k, v in report["summary"].items())
    lines.extend(["", "## 期末福利现金流折现", "", "|编号|年限|金额|年利率 %|现值|",
                  "|---|---:|---:|---:|---:|"])
    for row in report["cash_flows"]:
        lines.append("|`{id}`|{years}|{amount}|{rate_pct}|{pv}|".format(**row))
    return "\n".join(lines)


def demo():
    return dict(opening_dbo=950000, service_cost=45000, interest_cost=30000,
                benefits_paid=40000, amendments=5000, known_remeasurement=8000,
                closing_dbo=1000000, closing_assets=820000, reported_deficit=179999,
                tolerance=10, curve=[dict(years=1, rate_pct=3), dict(years=2, rate_pct=4)],
                cash_flows=[dict(id="A", years=1, amount=412000),
                            dict(id="B", years=2, amount=648960)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数错误，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", metavar="PATH")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(Path(args.input).read_text(encoding="utf-8-sig"))
        result = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        message = str(exc) if type(exc) is ValueError else "请检查文件路径、UTF-8 编码和 JSON 内容"
        print(f"输入错误：{message}", file=sys.stderr)
        return 1
    print(markdown(result) if args.format == "md" else json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and result["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
