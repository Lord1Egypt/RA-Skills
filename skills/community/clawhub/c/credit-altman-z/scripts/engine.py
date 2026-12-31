#!/usr/bin/env python3
"""企业财务困境五因子测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业财务困境五因子测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或授信建议。"
FACTORS = (
    ("working_capital", "营运资本", "assets", D("1.2")),
    ("retained_earnings", "留存收益", "assets", D("1.4")),
    ("ebit", "息税前利润", "assets", D("3.3")),
    ("equity_value", "权益市值", "liabilities", D("0.6")),
    ("sales", "销售收入", "assets", D("1")),
)
AMOUNTS = {key for key, *_ in FACTORS} | {"assets", "liabilities"}
DEFAULT_BANDS = {"lower": "1.81", "upper": "2.99"}
ZERO = D("0")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 需要普通十进制，整数最多30位，小数最多12位")
    return D(token) or ZERO


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    # 保留原文以免微小数重新转成指数形式。
    number(token, "JSON 数值")
    return token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填字段为 " + ", ".join(sorted(required)))


def period(row):
    fields(row, AMOUNTS | {"id"})
    identifier = row["id"]
    if not isinstance(identifier, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", identifier):
        raise ValueError("id 须为 YYYY-MM-DD 期末日期")
    date.fromisoformat(identifier)
    values = {key: number(row[key], key) for key in sorted(AMOUNTS)}
    if values["assets"] <= ZERO or values["liabilities"] <= ZERO:
        raise ValueError("资产和负债须为正数")
    if values["sales"] < ZERO or values["equity_value"] < ZERO:
        raise ValueError("销售收入和权益市值不得为负")
    return values


def plain(value):
    return format(value.normalize(), "f") if value else "0"


def display(numerator, denominator):
    return plain((numerator / denominator).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def score(row, lower, upper):
    values = period(row)
    # 先通分再求和，避免循环小数在边界处改变判档。
    denominator = values["assets"] * values["liabilities"]
    numerator = ZERO
    factors = {}
    for key, _, divisor, weight in FACTORS:
        amount, base = values[key], values[divisor]
        other = values["assets" if divisor == "liabilities" else "liabilities"]
        numerator += amount * weight * other
        factors[key] = dict(ratio=display(amount, base), contribution=display(amount * weight, base))
    if numerator < lower * denominator:
        band = "CRITICAL"
    elif numerator < upper * denominator:
        band = "WARNING"
    else:
        band = "OK"
    result = dict(id=row["id"], score=display(numerator, denominator), band=band, factors=factors)
    return result, values, numerator, denominator


def change(a, b, c, d):
    """本期 c/d 减前期 a/b，仅最终展示时舍入。"""
    return display(c * b - a * d, b * d)


def calculate(data):
    # 两期分母交叉相乘至多四个42位数，另留权重及舍入保护位。
    with localcontext(Context(prec=200, rounding=ROUND_HALF_UP)):
        fields(data, {"periods"}, {"bands"})
        rows = data["periods"]
        if not isinstance(rows, list) or len(rows) != 2:
            raise ValueError("periods 须为两期数组")
        bands = data.get("bands", DEFAULT_BANDS)
        fields(bands, {"lower", "upper"})
        lo, hi = (number(bands[k], k) for k in ("lower", "upper"))
        if lo >= hi:
            raise ValueError("lower 必须小于 upper")
        first, a, n1, d1 = score(rows[0], lo, hi)
        last, b, n2, d2 = score(rows[1], lo, hi)
        if first["id"] >= last["id"]:
            raise ValueError("两期 id 不得重复且须按日期递增")
        deltas = {key: change(a[key] * w, a[base], b[key] * w, b[base])
                  for key, _, base, w in FACTORS}
        crossed = [key for key, limit in (("lower", lo), ("upper", hi))
                   if (n1 < limit * d1) != (n2 < limit * d2)]
        if crossed and n2 * d1 < n1 * d2:
            crossed.reverse()
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    bands=dict(lower=plain(lo), upper=plain(hi)), periods=[first, last],
                    score_delta=change(n1, d1, n2, d2), factor_deltas=deltas,
                    band_crossed=bool(crossed), crossed_limits=crossed, level=last["band"])


def build_demo_data():
    return {"periods": [
        dict(id="2024-12-31", working_capital=250, retained_earnings=200, ebit=100,
             equity_value=800, sales=1200, assets=1000, liabilities=400),
        dict(id="2025-12-31", working_capital=-50, retained_earnings=50, ebit=-20,
             equity_value=300, sales=800, assets=1000, liabilities=600),
    ]}


def render_markdown(report):
    first, last = report["periods"]
    limits = report["bands"]
    crossing = " → ".join(report["crossed_limits"]) or "无"
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"阈值（{POLICY}）按未舍入分数判档，低于 {limits['lower']} 为 CRITICAL，"
             f"达到 {limits['upper']} 为 OK，其余为 WARNING。", "",
             f"前期 {first['id']} 得分 {first['score']}（{first['band']}），"
             f"本期 {last['id']} 得分 {last['score']}（{last['band']}）。",
             "", f"得分变化 **{report['score_delta']}**，跨越阈值 **{crossing}**。", "",
             "|因子|分母|权重|前期比率|本期比率|前期贡献|本期贡献|贡献变化|",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for key, label, base, weight in FACTORS:
        a, b = first["factors"][key], last["factors"][key]
        divisor = "负债" if base == "liabilities" else "资产"
        lines.append(f"|{label}|{divisor}|{weight}|{a['ratio']}|{b['ratio']}|"
                     f"{a['contribution']}|{b['contribution']}|{report['factor_deltas'][key]}|")
    return "\n".join(lines + ["", "各项独立四舍五入至最多六位小数，合计可能有尾差。"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="任一期为 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    if args.strict_exit and any(row["band"] == "CRITICAL" for row in report["periods"]):
        return 2
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
