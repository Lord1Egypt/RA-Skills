#!/usr/bin/env python3
"""资产补助递延收益释放核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "资产补助递延收益释放核算"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。"


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,2})?", token):
        raise ValueError("仅支持普通十进制金额，整数最多 24 位，小数最多 2 位")
    return Decimal(token)


def amount(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("amount 应为十进制金额")
    number = parse_number(str(value))
    if number < ZERO:
        raise ValueError("金额不可为负")
    return number.copy_abs().quantize(CENT, rounding=ROUND_HALF_UP)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("日期不存在") from None
    return value


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("缺少字段或存在额外字段，必填 " + ", ".join(sorted(required)))


def read_rows(data, key, seen, cutoff):
    rows = data[key]
    if not isinstance(rows, list) or len(rows) > 10000 or (not rows and key != "posted"):
        raise ValueError(f"{key} 须为至多一万条的数组，仅 posted 可为空")
    by_date = {}
    previous = ""
    for row in rows:
        fields(row, {"id", "date", "amount"})
        ident = row["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[\w.-]{1,64}", ident) or ident in seen:
            raise ValueError(f"{key} 的 id 无效或重复")
        seen.add(ident)
        when = day(row["date"])
        if when < previous or (key == "depreciation" and when == previous):
            raise ValueError(f"{key} 日期逆序或折旧日期重复")
        if key != "depreciation" and when > cutoff:
            raise ValueError(f"{key} 超出截止日或处置日")
        value = amount(row["amount"])
        if key == "receipts" and not value:
            raise ValueError("收款须大于零")
        by_date.setdefault(when, []).append((ident, value))
        previous = when
    return by_date


def calculate(data):
    with localcontext() as ctx:
        # 两项合计各至多 28 位整数，保留足够精度区分半分两侧的商。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, {"as_of", "receipts", "depreciation", "posted"}, {"disposal_date"})
    cutoff = day(data["as_of"])
    disposal = day(data["disposal_date"]) if "disposal_date" in data else None
    if disposal and disposal > cutoff:
        raise ValueError("处置日不得晚于截止日")
    seen = set()
    receipts, schedule, posted = (
        read_rows(data, key, seen, disposal or cutoff)
        for key in ("receipts", "depreciation", "posted")
    )
    if posted and min(posted) < min(receipts):
        raise ValueError("入账早于首次收款")
    remaining = sum((rows[0][1] for rows in schedule.values()), ZERO)
    dates = set(receipts) | set(schedule) | set(posted)
    if disposal:
        dates.add(disposal)
    balance = book = received = released = booked = ZERO
    snapshots, ledger, alerts = [], [], []
    for when in sorted(dates):
        if when > (disposal or cutoff):
            break
        incoming = ZERO
        for ident, value in receipts.get(when, []):
            incoming += value
            balance += value
            book += value
            snapshots.append(dict(id=ident, date=when, amount=value, balance=balance,
                                  book_balance=book, remaining_depreciation=remaining))
        if balance and not remaining and when != disposal:
            raise ValueError(f"{when} 可分摊折旧已耗尽，仍有待释放补助")
        current = schedule[when][0][1] if when in schedule else ZERO
        regular = ZERO
        if current:
            regular = (balance * current / remaining).quantize(CENT, rounding=ROUND_HALF_UP)
        residual = balance - regular if when == disposal else ZERO
        expected = regular + residual
        actual = sum((v for _, v in posted.get(when, [])), ZERO)
        difference = actual - expected
        balance -= expected
        book -= actual
        received += incoming
        released += expected
        booked += actual
        ledger.append(dict(date=when, received=incoming, depreciation=current,
                           remaining_depreciation=remaining, regular=regular, residual=residual,
                           expected=expected, posted=actual, difference=difference,
                           balance=balance, book_balance=book))
        if difference:
            alerts.append(dict(level="CRITICAL", date=when,
                               code="OVER_POSTED" if difference > ZERO else "UNDER_POSTED",
                               difference=difference))
        remaining -= current
    totals = dict(received=received, expected=released, posted=booked,
                  difference=booked - released, balance=balance, book_balance=book)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=cutoff,
                disposal_date=disposal, receipts=snapshots, ledger=ledger,
                totals=totals, alerts=alerts)


def build_demo_data():
    return {
        "as_of": "2025-03-31", "disposal_date": "2025-03-15",
        "receipts": [{"id": "R1", "date": "2025-01-01", "amount": "9000"},
                     {"id": "R2", "date": "2025-02-12", "amount": "2000"}],
        "depreciation": [{"id": "D1", "date": "2025-01-31", "amount": "5000"},
                         {"id": "D2", "date": "2025-02-28", "amount": "5000"},
                         {"id": "D3", "date": "2025-03-31", "amount": "5000"}],
        "posted": [{"id": "P1", "date": "2025-01-31", "amount": "3000"},
                   {"id": "P2", "date": "2025-02-28", "amount": "4000"},
                   {"id": "P3", "date": "2025-03-15", "amount": "3900"}],
    }


def render_markdown(report):
    t = report["totals"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"差异阈值 0.00 元（{POLICY}）。",
             f"截至 {report['as_of']}，处置日 {report['disposal_date'] or '无'}。金额单位为元。",
             "", "## 核对结果", "",
             f"收款 {t['received']}，应释放 {t['expected']}，已记 {t['posted']}，"
             f"差额（已记减应释放）{t['difference']}。",
             f"测算余额 {t['balance']}，账面余额 {t['book_balance']}。", ""]
    for alert in report["alerts"]:
        label = "多记" if alert["code"] == "OVER_POSTED" else "少记"
        lines.append(f"- **CRITICAL** {alert['date']} {label}，差额 {alert['difference']}")
    if not report["alerts"]:
        lines.append("逐日核对一致。")
    lines += ["", "## 逐笔收款（当日释放前）", "",
              "|编号|日期|收款|测算余额|账面余额|剩余折旧（含当日）|",
              "|---|---|---:|---:|---:|---:|"]
    for row in report["receipts"]:
        lines.append("|" + "|".join(map(str, row.values())) + "|")
    lines += ["", "## 逐日释放与对账", "",
              "|日期|收款|折旧|剩余折旧（含当日）|分摊|处置结清|应释放|已记|差额|测算余额|账面余额|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["ledger"]:
        lines.append("|" + "|".join(map(str, row.values())) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重差异时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_int=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
