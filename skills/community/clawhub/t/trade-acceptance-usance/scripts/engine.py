#!/usr/bin/env python3
"""远期承兑汇票到期日核算。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "远期承兑汇票到期日核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。请复核票据条款及日历。"
ZERO = D("0")
DAY = timedelta(days=1)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要普通十进制数")
    if not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", str(value)):
        raise ValueError("仅接受普通十进制数，禁止指数和非有限值")
    n = D(value)
    return n if n else ZERO


def days(value, key):
    n = number(value)
    if n < ZERO or n != n.to_integral_value() or n > D(date.max.toordinal()):
        raise ValueError(f"{key} 须为日期范围内的非负整数")
    return n


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def calendar_data(obj):
    fields(obj, "start end closed")
    start, end = parse_date(obj["start"]), parse_date(obj["end"])
    if start > end or not isinstance(obj["closed"], list):
        raise ValueError("日历范围颠倒或 closed 非数组")
    closed = set()
    for item in obj["closed"]:
        day = parse_date(item)
        if not start <= day <= end or day in closed:
            raise ValueError("休业日越界或重复")
        closed.add(day)
    return start, end, closed


def adjust(nominal, calendar):
    start, end, closed = calendar
    if not start <= nominal <= end:
        raise ValueError("日历未覆盖名义到期日")
    current = nominal
    while current in closed:
        if current == date.max or (current + DAY).month != nominal.month:
            current = nominal
            while current in closed:
                if current <= start:
                    raise ValueError("日历缺少回退日期")
                current -= DAY
            break
        if current >= end:
            raise ValueError("日历缺少顺延日期")
        current += DAY
    return current


def rounded(value):
    result = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(result if result else abs(result), "f")


def calculate(data):
    fields(data, "calendar invoices", "max_delay_days")
    calendar = calendar_data(data["calendar"])
    invoices = data["invoices"]
    if not isinstance(invoices, list) or not invoices:
        raise ValueError("invoices 须为非空数组")
    limit = days(data["max_delay_days"], "max_delay_days") if "max_delay_days" in data else None
    with localcontext() as ctx:
        # 票面最多 60 位整数、两位小数，额外覆盖汇总、乘积和除法舍入。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        rows, alerts, seen, groups = [], [], set(), {}
        total = weighted = ZERO
        for item in invoices:
            fields(item, "id amount acceptance_date tenor_days grace_days")
            key = item["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]+", key):
                raise ValueError("票据 ID 为空或含非法字符")
            if key in seen:
                raise ValueError("票据 ID 重复")
            seen.add(key)
            amount = number(item["amount"])
            if amount <= ZERO or amount.adjusted() >= 60 or amount != amount.quantize(D("0.01")):
                raise ValueError("金额须为正，整数最多 60 位，精确到分")
            amount = amount.quantize(D("0.01"))
            accepted = parse_date(item["acceptance_date"])
            tenor = days(item["tenor_days"], "tenor_days")
            grace = days(item["grace_days"], "grace_days")
            if tenor + grace > D((date.max - accepted).days):
                raise ValueError("名义到期日超出日期范围")
            nominal = accepted + timedelta(days=int(tenor + grace))
            adjusted = adjust(nominal, calendar)
            delay = D((adjusted - nominal).days)
            if adjusted < accepted:
                alerts.append(dict(id=key, level="CRITICAL", code="BEFORE_ACCEPTANCE",
                                   message="调整日早于承兑日，存在日期冲突"))
            elif limit is not None and delay > limit:
                alerts.append(dict(id=key, level="CRITICAL", code="DELAY_EXCEEDED",
                                   message="顺延超过拟议上限"))
            elif delay:
                alerts.append(dict(id=key, level="WARNING", code="DATE_ROLLED",
                                   message="休业日顺延" if delay > ZERO else "跨月改为回退"))
            rows.append(dict(id=key, amount=rounded(amount), acceptance_date=accepted.isoformat(),
                             tenor_days=int(tenor), grace_days=int(grace),
                             nominal_date=nominal.isoformat(), adjusted_date=adjusted.isoformat(),
                             delay_days=int(delay)))
            groups[adjusted] = groups.get(adjusted, ZERO) + amount
            total += amount
            weighted += amount * delay
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    max_delay_days=int(limit) if limit is not None else None,
                    invoices=rows, by_date=[dict(adjusted_date=d.isoformat(), amount=rounded(a))
                                            for d, a in sorted(groups.items())],
                    total_amount=rounded(total), weighted_delay_days=rounded(weighted / total),
                    alerts=alerts)


def build_demo_data():
    return dict(calendar=dict(start="2026-06-01", end="2026-06-30",
                              closed=["2026-06-13", "2026-06-14", "2026-06-30"]),
                max_delay_days=1,
                invoices=[dict(id=key, amount=amount, acceptance_date="2026-05-14",
                               tenor_days=tenor, grace_days=grace)
                          for key, amount, tenor, grace in [
                              ("A", "80000", 30, 0), ("B", "40000", 30, 2),
                              ("C", "20000", 45, 2)]])


def render_markdown(r):
    limit = r["max_delay_days"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"单票顺延上限（{POLICY}）"
             + ("未设置" if limit is None else f"为 {limit} 天"),
             "", f"总金额 {r['total_amount']} 元，金额加权延迟 {r['weighted_delay_days']} 天。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} `{a['id']}` {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐票核算", "", "|票据|金额（元）|承兑日|期限（天）|宽限（天）|名义日|调整日|延迟（天）|",
              "|---|---:|---|---:|---:|---|---|---:|"]
    for x in r["invoices"]:
        lines.append("|`{id}`|{amount}|{acceptance_date}|{tenor_days}|{grace_days}|"
                     "{nominal_date}|{adjusted_date}|{delay_days}|".format(**x))
    lines += ["", "## 到期金额汇总", "", "|调整日|金额（元）|", "|---|---:|"]
    lines.extend("|{adjusted_date}|{amount}|".format(**x) for x in r["by_date"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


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
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
