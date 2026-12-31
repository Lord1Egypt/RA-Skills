#!/usr/bin/env python3
"""权益法超额亏损恢复核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "权益法超额亏损恢复核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "本工具仅辅助核算，不构成最终审计结论或入账依据。"
ZERO = D("0")
CENT = D("0.01")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 需用普通十进制，整数最多30位，小数最多12位")
    n = D(token)
    return n if n else ZERO


def parse_numeric(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_numeric, parse_int=parse_numeric,
                      parse_constant=parse_numeric, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象必须且仅包含 {required}")


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def calculate(data):
    # 最多 119988 个不同月份。30 位整数累加最多增加 6 位，乘积最多 24 位小数。
    with localcontext() as ctx:
        ctx.prec = 72
        ctx.rounding = ROUND_HALF_UP
        return roll_forward(data)


def roll_forward(data):
    fields(data, "opening_investment opening_suspended ownership periods")
    investment = number(data["opening_investment"], "opening_investment")
    suspended = number(data["opening_suspended"], "opening_suspended")
    ownership = number(data["ownership"], "ownership")
    if not ZERO < ownership <= D("1"):
        raise ValueError("ownership 须大于 0 且不超过 1")
    if min(investment, suspended) < ZERO or (investment and suspended):
        raise ValueError("期初余额不得为负，两项不能同时为正")
    if not isinstance(data["periods"], list) or not data["periods"]:
        raise ValueError("periods 必须是非空数组")

    rows, alerts = [], []
    report = dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER,
                  ownership=format(ownership.normalize(), "f"),
                  opening_investment=money(investment), opening_suspended=money(suspended),
                  periods=rows, alerts=alerts)
    previous = ""
    total = ZERO
    for item in data["periods"]:
        fields(item, "period result")
        period = item["period"]
        if (not isinstance(period, str)
                or not re.fullmatch(r"(?!0000)[0-9]{4}-(?:0[1-9]|1[0-2])", period)):
            raise ValueError("period 须为有效年月 YYYY-MM")
        if period <= previous:
            raise ValueError("期间不得重复或倒序")
        previous = period
        result = number(item["result"], "result")
        share = result * ownership
        added = absorbed = ZERO
        if share < ZERO:
            recognized = max(share, -investment)
            added = recognized - share
        else:
            absorbed = min(share, suspended)
            recognized = share - absorbed
        investment += recognized
        suspended += added - absorbed
        total += recognized
        rows.append(dict(period=period, result=money(result), attributable=money(share),
                         recognized=money(recognized), added=money(added),
                         absorbed=money(absorbed), closing_investment=money(investment),
                         closing_suspended=money(suspended)))
        if added > ZERO:
            alerts.append(dict(period=period, level="CRITICAL", code="NEW_EXCESS",
                               message="本期新增未确认亏损，请复核。"))
        elif suspended > ZERO:
            alerts.append(dict(period=period, level="WARNING", code="OUTSTANDING",
                               message="期末仍有未确认亏损。"))
    report.update(total_recognized=money(total), closing_investment=money(investment),
                  closing_suspended=money(suspended))
    return report


def build_demo_data():
    return dict(opening_investment=30000, opening_suspended=0, ownership="0.30",
                periods=[dict(period="2025-01", result=-40000),
                         dict(period="2025-02", result=-80000),
                         dict(period="2025-03", result=10000),
                         dict(period="2025-04", result=25000)])


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"预警规则为{r['policy']}。金额单位为元，按未舍入金额滚存及判断。",
             f"持股比例（小数）{r['ownership']}，期初投资 {r['opening_investment']}，"
             f"期初未确认亏损 {r['opening_suspended']}。", "", "## 分期核算", "",
             "|期间|被投资方损益|应享损益|确认损益|新增未确认亏损|弥补亏损|期末投资|期末未确认亏损|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["periods"]:
        lines.append("|{period}|{result}|{attributable}|{recognized}|{added}|{absorbed}|"
                     "{closing_investment}|{closing_suspended}|".format(**row))
    lines.extend(["", f"累计确认损益 {r['total_recognized']}，期末投资 {r['closing_investment']}，"
                  f"期末未确认亏损 {r['closing_suspended']}。", "", "## 复核提示", ""])
    for alert in r["alerts"]:
        lines.append("- {period} **{level}** {code}　{message}".format(**alert))
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有严重提示时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
