#!/usr/bin/env python3
"""股息抵免账户分配核算。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Context, Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "股息抵免账户分配核算"
POLICY = "税率、附加比例与赤字判定口径均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或税务意见。"
ZERO = Decimal("0")
ONE = Decimal("1")
CENT = Decimal("0.01")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?", raw):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 36 位")
    return Decimal(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    n = token(str(value)) if not isinstance(value, Decimal) else value
    if not n.is_finite() or n.adjusted() >= 36 or not -36 <= n.as_tuple().exponent <= 0 or n < ZERO:
        raise ValueError(f"{key} 超出非负十进制范围")
    return n or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 存在重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def ratio(n):
    return format(n.normalize(), "f")


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def calculate(data):
    # 三个输入量相乘最多 216 位，留足累计及除法舍入保护位。
    with localcontext(Context(prec=320, rounding=ROUND_HALF_UP)):
        return ledger(data)


def ledger(data):
    fields(data, "opening_balance r events")
    opening = number(data["opening_balance"], "opening_balance")
    rate = number(data["r"], "r")
    if rate >= ONE:
        raise ValueError("r 必须小于 1")
    if not isinstance(data["events"], list) or not data["events"]:
        raise ValueError("events 必须为非空数组")

    # 所有余额、借记额均以 (1-r) 为公共分母，只在展示时做除法。
    denominator = ONE - rate
    balance = opening * denominator
    first = None
    previous = ""
    seen = set()
    rows = []
    for index, event in enumerate(data["events"], 1):
        base = "id timestamp type amount"
        dividend = isinstance(event, dict) and event.get("type") == "dividend"
        fields(event, base + " attachment_fraction" if dividend else base)
        if not dividend and event["type"] != "deposit":
            raise ValueError(f"第 {index} 笔类型无效")
        ident, stamp = event["id"], event["timestamp"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", ident):
            raise ValueError(f"第 {index} 笔 ID 无效")
        if ident in seen:
            raise ValueError(f"第 {index} 笔 ID 重复")
        seen.add(ident)
        if not isinstance(stamp, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", stamp):
            raise ValueError(f"第 {index} 笔时间格式无效")
        datetime.fromisoformat(stamp)
        if stamp <= previous:
            raise ValueError("时间必须严格递增")
        previous = stamp
        amount = number(event["amount"], "amount")
        if not amount:
            raise ValueError("发生额必须为正")
        row = dict(id=ident, timestamp=stamp, type=event["type"], amount=money(amount))
        if dividend:
            fraction = number(event["attachment_fraction"], "attachment_fraction")
            if fraction > ONE:
                raise ValueError("附加比例不能超过 1")
            full = amount * rate
            debit = full * fraction
            balance -= debit
            row.update(attachment_fraction=ratio(fraction), full_credit=money(full / denominator),
                       attached_credit=money(debit / denominator),
                       grossed_dividend=money((amount * denominator + debit) / denominator))
        else:
            balance += amount * denominator
        row["balance"] = money(balance / denominator)
        row["in_deficit"] = balance < ZERO
        if row["in_deficit"] and first is None:
            first = dict(id=ident, timestamp=stamp, shortfall=money(-balance / denominator))
        rows.append(row)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, r=ratio(rate),
                opening_balance=money(opening), closing_balance=rows[-1]["balance"],
                status="CRITICAL" if first else "OK", first_deficit=first, events=rows)


def markdown(report):
    first = report["first_deficit"]
    alert = (f"首次赤字发生于 {first['timestamp']}，流水 `{first['id']}`，缺口 {first['shortfall']}。"
             if first else "全程无赤字。")
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "",
             f"税率 {report['r']}，期初余额 {report['opening_balance']}，期末余额 {report['closing_balance']}。",
             "", f"**{report['status']}** {alert}", "",
             "## 账户流水", "", "金额显示两位小数，赤字按未舍入余额判断。", "",
             "|时间|ID|类型|发生额|附加比例|全额抵免|实际抵免|还原股息|余额|赤字|",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["events"]:
        kind = "缴税入账" if row["type"] == "deposit" else "股息分配"
        detail = "|".join(row.get(k, "—") for k in
                          ("attachment_fraction", "full_credit", "attached_credit", "grossed_dividend"))
        flag = "是" if row["in_deficit"] else "否"
        lines.append(f"|{row['timestamp']}|`{row['id']}`|{kind}|{row['amount']}|{detail}|{row['balance']}|{flag}|")
    return "\n".join(lines)


def demo():
    return dict(opening_balance=20, r="0.25", events=[
        dict(id="T1", timestamp="2026-01-01T09:00:00", type="deposit", amount=30),
        dict(id="D1", timestamp="2026-01-02T09:00:00", type="dividend", amount=120, attachment_fraction="0.5"),
        dict(id="D2", timestamp="2026-01-03T09:00:00", type="dividend", amount=120, attachment_fraction=1),
        dict(id="T2", timestamp="2026-01-04T09:00:00", type="deposit", amount=15)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现赤字返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
