#!/usr/bin/env python3
"""航次装卸许可时间速遣结算。区间端点为同一航次起点后的小时数。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "航次装卸许可时间速遣结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或结算依据。"
ZERO = D("0")
RATES = ("loading_tph", "discharge_tph", "despatch_per_hour")
LABELS = {
    "loading_hours": "装货许可时间",
    "discharge_hours": "卸货许可时间",
    "allowed_hours": "合并许可时间",
    "work_hours": "合并作业时间",
    "excluded_hours": "作业内扣除时间",
    "used_hours": "净作业时间",
    "saved_hours": "可计费节省时间",
    "despatch_amount": "速遣费",
}


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) and value.is_finite() else str(value)
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 仅支持普通十进制，整数最多24位，小数最多12位")
    result = D(token)
    if result < ZERO:
        raise ValueError(f"{key} 不得为负")
    return result or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=number,
                      parse_int=number, parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required):
        raise ValueError("字段须恰为 " + ", ".join(required))


def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def overlap(work, exclusions):
    i = j = 0
    total = ZERO
    while i < len(work) and j < len(exclusions):
        a, b = work[i]
        c, d = exclusions[j]
        total += max(ZERO, min(b, d) - max(a, c))
        if b <= d:
            i += 1
        if d <= b:
            j += 1
    return total


def collect(rows, key, seen, alerts):
    if not isinstance(rows, list) or (key == "work" and not rows):
        raise ValueError(f"{key} 必须为数组且作业不能为空")
    spans = []
    for index, row in enumerate(rows):
        fields(row, ("id", "start", "end"))
        uid = row["id"]
        if (not isinstance(uid, str) or not uid or uid != uid.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159
                       or c in "\u2028\u2029" or 0xD800 <= ord(c) <= 0xDFFF for c in uid)):
            raise ValueError("区间 ID 无效")
        if uid in seen:
            raise ValueError("区间 ID 重复")
        seen.add(uid)
        start, end = number(row["start"], "start"), number(row["end"], "end")
        if end == start:
            raise ValueError("区间长度必须大于零")
        if end < start:
            alerts.append(dict(level="CRITICAL", code="INVERTED_INTERVAL",
                               message=f"{key}[{index}] 结束早于开始"))
        spans.append((start, end))
    return merge(spans)


def display(value, scale):
    rounded = value.quantize(D(scale), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # Up to four 36-digit factors before division, with guard digits for ties.
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, ("cargo_tons", *RATES, "work", "exclusions"))
    tons = number(data["cargo_tons"], "cargo_tons")
    if not tons:
        raise ValueError("cargo_tons 必须为正")
    alerts = []
    rates = {key: number(data[key], key) for key in RATES}
    for key, rate in rates.items():
        if not rate:
            alerts.append(dict(level="CRITICAL", code="ZERO_RATE", message=f"{key} 为零"))
    seen = set()
    work = collect(data["work"], "work", seen, alerts)
    exclusions = collect(data["exclusions"], "exclusions", seen, alerts)
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts, result=None)
    if alerts:
        return report

    loading, discharge, price = (rates[key] for key in RATES)
    gross = sum((end - start for start, end in work), ZERO)
    excluded = overlap(work, exclusions)
    used = gross - excluded
    # Compare and price on a common denominator before any recurring division.
    denominator = loading * discharge
    allowed = tons * (loading + discharge)
    balance = allowed - used * denominator
    if balance < ZERO:
        alerts.append(dict(level="WARNING", code="OVERRUN", message="净作业时间超过合并许可时间"))
    saved = max(ZERO, balance)
    hours = dict(loading_hours=tons / loading, discharge_hours=tons / discharge,
                 allowed_hours=allowed / denominator, work_hours=gross,
                 excluded_hours=excluded, used_hours=used, saved_hours=saved / denominator)
    result = {key: display(value, "0.000001") for key, value in hours.items()}
    result["despatch_amount"] = display(saved * price / denominator, "0.01")
    report["result"] = result
    return report


def build_demo_data():
    return dict(cargo_tons=6000, loading_tph=600, discharge_tph=500, despatch_per_hour=250,
                work=[dict(id="L", start=0, end=10), dict(id="D", start=16, end=28)],
                exclusions=[dict(id="X", start=2, end=4), dict(id="Y", start=3, end=5),
                            dict(id="Z", start=25, end=24)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"参数口径为 {POLICY}。{NOTICE}", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    if report["result"] is None:
        lines.extend(["", "存在冲突，暂停结算。"])
    else:
        lines.extend(["", "## 结算明细", "", "|项目|数值|单位|", "|---|---:|---|"])
        for key, label in LABELS.items():
            unit = "元" if key == "despatch_amount" else "小时"
            lines.append(f"|{label}|{report['result'][key]}|{unit}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="演示倒置区间")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_json(args.input))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["result"] is None else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
