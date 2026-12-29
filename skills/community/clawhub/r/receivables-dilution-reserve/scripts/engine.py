#!/usr/bin/env python3
"""应收池稀释准备金测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "应收池稀释准备金测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或计提指令。"
ZERO = D("0")
ONE = D("1")
SCALE = D("0.00000001")


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{field} 格式错误或超出位数限制")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{field} 不得为负")
    return n if n else ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    number(token, "JSON 数值")
    return token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=raw_number,
                      parse_int=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def plain(n):
    return format(n.normalize(), "f")


def ratio(top, bottom):
    # 非负比率的第九位决定八位半入。整除取到该位，避免循环除法和二次舍入。
    digits = top.scaleb(9) // bottom
    return format(digits.scaleb(-9).quantize(SCALE, rounding=ROUND_HALF_UP), "f")


def sum_rates(terms):
    """将非零月度比率两两通分求和，避免逐月反复乘以长分母。"""
    while len(terms) > 1:
        merged = []
        for i in range(1, len(terms), 2):
            a, b = terms[i - 1]
            c, d = terms[i]
            if b == d:
                merged.append((a + c, b))
            else:
                merged.append((a * d + c * b, b * d))
        if len(terms) % 2:
            merged.append(terms[-1])
        terms = merged
    return terms[0] if terms else (ZERO, ONE)


def calculate(data):
    fields(data, "months stress_multiple horizon_sales pool_balance")
    months = data["months"]
    if not isinstance(months, list) or not months:
        raise ValueError("months 必须为非空数组")
    with localcontext() as ctx:
        # 按 18 位小数对齐后每项最多 48 位。最终乘积至多含 2N+4 项，
        # 另留月份计数、加法进位和输出缩放空间。长序列须同步扩大指数范围。
        ctx.prec = 256 + 100 * len(months)
        ctx.Emax = ctx.prec
        ctx.Emin = -ctx.prec
        ctx.rounding = ROUND_HALF_UP
        return compute(data, months)


def compute(data, months):
    stress = number(data["stress_multiple"], "stress_multiple")
    horizon = number(data["horizon_sales"], "horizon_sales")
    pool = number(data["pool_balance"], "pool_balance")
    alerts, rows = [], []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  stress_multiple=plain(stress), horizon_sales=plain(horizon),
                  pool_balance=plain(pool), months=rows, alerts=alerts,
                  mean_rate=None, peak_rate=None, peak_to_mean=None,
                  volatility_rate=None, stressed_rate=None, horizon_ratio=None,
                  reserve_rate=None)
    previous = ""
    terms = []
    peak, base = ZERO, ONE
    for row in months:
        fields(row, "month credits lagged_sales")
        month = row["month"]
        if not isinstance(month, str) or not re.fullmatch(
                r"(?!0000)[0-9]{4}-(?:0[1-9]|1[0-2])", month):
            raise ValueError("month 须为有效年月 YYYY-MM")
        if month <= previous:
            raise ValueError("月份不得重复或倒序")
        previous = month
        credit = number(row["credits"], "credits")
        sales = number(row["lagged_sales"], "lagged_sales")
        rows.append(dict(month=month, credits=plain(credit), lagged_sales=plain(sales),
                         dilution_rate=ratio(credit, sales) if sales else None))
        if not sales:
            alerts.append(dict(level="CRITICAL", code="ZERO_SALES",
                               message=f"{month} 匹配销售额为零，无法计算整组稀释率。"))
            continue
        # 零贷项仍计入均值的月份数，无需将其销售额乘入公分母。
        if credit:
            terms.append((credit, sales))
        if credit * base > peak * sales:
            peak, base = credit, sales

    if pool:
        report["horizon_ratio"] = ratio(horizon, pool)
    else:
        alerts.append(dict(level="CRITICAL", code="EMPTY_POOL",
                           message="应收池余额为零，无法计算准备金率。"))
    if any(a["code"] == "ZERO_SALES" for a in alerts):
        return report

    total, denominator = sum_rates(terms)
    denominator *= D(len(months))
    report.update(mean_rate=ratio(total, denominator), peak_rate=ratio(peak, base))
    if total:
        # 均值为 total / denominator，峰值为 peak / base。
        excess = peak * denominator - total * base
        report["peak_to_mean"] = ratio(peak * denominator, base * total)
        vol_num = excess * peak
        vol_den = base * base * total
    else:
        alerts.append(dict(level="WARNING", code="ALL_ZERO_CREDITS",
                           message="各月贷项均为零，跳过峰均比，波动项取零。"))
        vol_num, vol_den = ZERO, ONE
    top = stress * total * vol_den + vol_num * denominator
    bottom = denominator * vol_den
    report.update(volatility_rate=ratio(vol_num, vol_den), stressed_rate=ratio(top, bottom))
    if pool:
        report["reserve_rate"] = ratio(top * horizon, bottom * pool)
    return report


def build_demo_data():
    return dict(stress_multiple="2.5", horizon_sales=800000, pool_balance=1200000,
                months=[dict(month="2025-01", credits=9000, lagged_sales=450000),
                        dict(month="2025-02", credits=16000, lagged_sales=400000),
                        dict(month="2025-03", credits=1200, lagged_sales=0)])


def render_markdown(r):
    def show(value):
        return "—" if value is None else value

    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"压力倍数 {r['stress_multiple']}（{r['policy']}），窗口销售额 {r['horizon_sales']}，"
             f"应收池余额 {r['pool_balance']}。比率以小数表示，— 表示不可用。", "",
             "## 月度明细", "", "|月份|贷项|滞后匹配销售额|稀释率|", "|---|---:|---:|---:|"]
    for m in r["months"]:
        lines.append(f"|{m['month']}|{m['credits']}|{m['lagged_sales']}|{show(m['dilution_rate'])}|")
    lines += ["", "## 测算结果", ""]
    for key, label in (("mean_rate", "月均稀释率"), ("peak_rate", "峰值"),
                       ("peak_to_mean", "峰均比"), ("volatility_rate", "波动项"),
                       ("stressed_rate", "压力稀释率"), ("horizon_ratio", "窗口销售额与池余额之比"),
                       ("reserve_rate", "准备金率")):
        lines.append(f"- {label}　{show(r[key])}")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
