#!/usr/bin/env python3
"""单日、单币种清算流水的净借记与超额占用测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "日内清算流动性峰值测算"
POLICY = "授信额度及收盘时点均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论。"
ZERO = D("0")


def amount(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("金额须为十进制数")
    token = str(value)
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,6})?", token):
        raise ValueError("金额限普通十进制，整数最多30位，小数最多6位")
    return D(token) or ZERO


def minutes(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError("时刻须为同日 HH:MM，范围 00:00 至 23:59")
    return D(value[:2]) * D(60) + D(value[3:])


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def valid_id(value):
    return (isinstance(value, str) and 1 <= len(value) <= 128 and value.strip() == value
            and not any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                        or 0xd800 <= ord(c) <= 0xdfff for c in value))


def display(value):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def calculate(data):
    with localcontext() as ctx:
        # 36 input digits plus carry for list length and minutes in one day.
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "opening_cash credit_line close_time settlements")
    opening = amount(data["opening_cash"])
    line = amount(data["credit_line"])
    close = minutes(data["close_time"])
    if min(opening, line) < ZERO or close == ZERO:
        raise ValueError("期初现金与额度不得为负，收盘须晚于 00:00")
    if not isinstance(data["settlements"], list):
        raise ValueError("settlements 必须为数组")

    alerts = []
    result = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  opening_cash=display(opening), credit_line=display(line),
                  close_time=data["close_time"], alerts=alerts, summary=None, timeline=[])
    seen = {}
    batches = {}
    previous = ZERO
    conflict = False
    for index, row in enumerate(data["settlements"], 1):
        fields(row, "id time amount")
        key = row["id"]
        if not valid_id(key):
            raise ValueError(f"第 {index} 笔 ID 无效")
        stamp = row["time"]
        minute = minutes(stamp)
        delta = amount(row["amount"])
        if minute < previous:
            raise ValueError(f"第 {index} 笔时刻倒序")
        previous = minute
        if key in seen:
            conflict = True
            alerts.append(dict(level="CRITICAL", code="DUPLICATE_ID",
                               message=f"第 {index} 笔与第 {seen[key]} 笔 ID 重复，暂停测算。"))
        else:
            seen[key] = index
        if minute > close:
            alerts.append(dict(level="WARNING", code="LATE_EVENT",
                               message=f"第 {index} 笔 {stamp} 已过收盘，排除。"))
        else:
            batches[stamp] = batches.get(stamp, ZERO) + delta
    if conflict:
        return result

    net = peak = area = ZERO
    trough = None
    stamps = list(batches)
    for i, stamp in enumerate(stamps):
        net += batches[stamp]
        if -net > peak:
            peak, trough = -net, stamp
        balance = opening + net
        excess = max(ZERO, -balance - line)
        end = minutes(stamps[i + 1]) if i + 1 < len(stamps) else close
        duration = end - minutes(stamp)
        area += excess * duration
        result["timeline"].append(dict(time=stamp, net=display(batches[stamp]),
                                       balance=display(balance), excess=display(excess),
                                       minutes=int(duration)))

    overdraft = max(ZERO, peak - opening)
    if overdraft > line:
        alerts.append(dict(level="CRITICAL", code="LINE_EXCEEDED",
                           message=f"{trough} 达到最大透支，超过拟议授信额度。"))
    result["summary"] = dict(peak_debit=display(peak), first_trough=trough,
                             peak_overdraft=display(overdraft), closing_cash=display(opening + net),
                             excess_cash_minutes=display(area))
    return result


def build_demo_data():
    return dict(opening_cash="1000", credit_line="500", close_time="17:00", settlements=[
        dict(id="A", time="09:00", amount="200"),
        dict(id="B", time="15:00", amount="-2200"),
        dict(id="C", time="15:00", amount="300"),
        dict(id="D", time="16:00", amount="100"),
        dict(id="E", time="17:01", amount="800"),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"期初现金 {r['opening_cash']} 元，授信额度 {r['credit_line']} 元，收盘 {r['close_time']}。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    s = r["summary"]
    if s is not None:
        lines += ["", "## 峰值与占用", "",
                  f"- 累计净借记峰值 {s['peak_debit']} 元，首次谷底 {s['first_trough'] or '无'}。",
                  f"- 透支峰值 {s['peak_overdraft']} 元，收盘余额 {s['closing_cash']} 元。",
                  f"- 超额占用积分 {s['excess_cash_minutes']} 元·分钟。",
                  "", "## 同时点净额明细（元）", "",
                  "|时刻|净入账|余额|超额|持续分钟|", "|---|---:|---:|---:|---:|"]
        for row in r["timeline"]:
            lines.append("|{time}|{net}|{balance}|{excess}|{minutes}|".format(**row))
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=amount, parse_int=amount, parse_constant=amount)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
