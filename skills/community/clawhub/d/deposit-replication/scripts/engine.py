"""无固定期限存款复制组合。"""

import argparse
import json
import re
import sys
from collections import deque
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "无固定期限存款复制组合"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或交易指令。"
ZERO = D(0)
CENT = D("0.01")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须提供十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("须用普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO:
        raise ValueError("不得为负数")
    return n or ZERO


def count(value):
    n = number(value)
    if not n or n != n.to_integral_value():
        raise ValueError("窗口和期限必须为正整数")
    return int(n)


class NumericToken(str):
    """保留 JSON 数字原文，并与字符串 ID 区分。"""


def token_number(token):
    if "e" in token.lower():
        raise ValueError("禁止科学计数法")
    number(token)
    # 保留原始小数位，避免极小数经 Decimal 转字符串后出现指数。
    return NumericToken(token)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token_number, parse_float=token_number,
                      parse_constant=token_number, object_pairs_hook=unique)


def fields(row, keys):
    if not isinstance(row, dict) or set(row) != set(keys.split()):
        raise ValueError(f"字段必须恰为 {keys}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def validate(data):
    fields(data, "history window tenors lots")
    for key in ("history", "tenors", "lots"):
        if not isinstance(data[key], list) or (key != "lots" and not data[key]):
            raise ValueError(f"{key} 应为数组，仅 lots 可空")
    window = count(data["window"])
    history = []
    for row in data["history"]:
        fields(row, "date balance")
        current = day(row["date"])
        if history and current <= history[-1][0]:
            raise ValueError("观察日期须严格递增")
        history.append((current, number(row["balance"])))
    if window > len(history):
        raise ValueError("观察记录不足一个窗口")
    shares = {}
    for row in data["tenors"]:
        fields(row, "days share")
        days = count(row["days"])
        if days in shares or days > (date.max - history[-1][0]).days:
            raise ValueError("期限重复或到期日越界")
        shares[days] = number(row["share"])
    if sum(shares.values(), ZERO) != D(1):
        raise ValueError("期限份额合计须精确等于 1")
    ids = set()
    book = {days: {} for days in sorted(shares)}
    first = history[window - 1][0]
    for row in data["lots"]:
        fields(row, "id days maturity amount")
        key = row["id"]
        if type(key) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) or key in ids:
            raise ValueError("批次 ID 无效或重复")
        ids.add(key)
        days, maturity, amount = count(row["days"]), day(row["maturity"]), number(row["amount"])
        if days not in book or not amount or not 0 <= (maturity - first).days <= days:
            raise ValueError("期初批次期限、金额或到期日无效")
        bucket = book[days]
        bucket[maturity] = bucket.get(maturity, ZERO) + amount
    return window, history, shares, book


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        window, history, shares, book = validate(data)
        periods, alerts = [], []
        minima = deque()
        for index, (current, balance) in enumerate(history):
            while minima and minima[0][0] <= index - window:
                minima.popleft()
            while minima and minima[-1][1] >= balance:
                minima.pop()
            minima.append((index, balance))
            if index + 1 < window:
                continue
            stable = minima[0][1]
            period = rebalance(current, balance, stable, shares, book)
            periods.append(period)
            if period["status"] != "OK":
                alerts.append(dict(date=current.isoformat(), level=period["status"],
                                   code="FUNDING_GAP" if period["status"] == "CRITICAL"
                                   else "LOCKED_EXCESS"))
        closing = [dict(days=d, maturity=m.isoformat(), amount=money(amount))
                   for d, bucket in book.items() for m, amount in sorted(bucket.items())]
        return dict(policy=POLICY, disclaimer=NOTICE, window=window, periods=periods,
                    closing_buckets=closing, alerts=alerts)


def rebalance(current, balance, stable, shares, book):
    matured, surviving = {}, {}
    for days, bucket in book.items():
        due = [m for m in bucket if m <= current]
        matured[days] = sum((bucket.pop(m) for m in due), ZERO)
        surviving[days] = sum(bucket.values(), ZERO)
    committed = sum(surviving.values(), ZERO)
    available = max(ZERO, stable - committed)
    excess = ZERO
    rows = []
    for days, bucket in book.items():
        target = stable * shares[days]
        held = surviving[days]
        locked = max(ZERO, held - target)
        excess += locked
        replacement = min(available, max(ZERO, target - held))
        available -= replacement
        committed += replacement
        maturity = current + timedelta(days=days)
        if replacement:
            bucket[maturity] = bucket.get(maturity, ZERO) + replacement
        rows.append(dict(days=days, target=money(target), matured=money(matured[days]),
                         surviving=money(held), replacement=money(replacement),
                         maturity=maturity.isoformat() if replacement else None,
                         locked_excess=money(locked), closing=money(held + replacement)))
    gap = max(ZERO, committed - balance)
    return dict(date=current.isoformat(), balance=money(balance), stable=money(stable),
                committed=money(committed), locked_excess=money(excess),
                overnight=money(max(ZERO, balance - committed)), funding_gap=money(gap),
                status="CRITICAL" if gap else "WARNING" if excess else "OK", tenors=rows)


def demo():
    return dict(window=2, history=[dict(date=f"2026-01-{i:02}", balance=b)
                                   for i, b in enumerate([100000, 120000, 80000, 30000, 90000], 1)],
                tenors=[dict(days=1, share="0.4"), dict(days=3, share="0.6")],
                lots=[dict(id="A", days=1, maturity="2026-01-02", amount=40000)])


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"窗口 {report['window']} 期、份额、补仓顺序及风险阈值均为{POLICY}。金额单位为元。"]
    for p in report["periods"]:
        lines += ["", f"## {p['date']} · {p['status']}", "",
                  f"余额 {p['balance']}，稳定本金 {p['stable']}，已配置 {p['committed']}，"
                  f"锁定超额 {p['locked_excess']}，隔夜资金 {p['overnight']}，缺口 {p['funding_gap']}。",
                  "", "|天数|目标|到期|存续|补仓|新到期日|锁定超额|期末|",
                  "|---:|---:|---:|---:|---:|---|---:|---:|"]
        lines.extend("|" + "|".join("-" if v is None else str(v) for v in t.values()) + "|"
                     for t in p["tenors"])
    lines += ["", "## 期末到期分布", "", "|天数|到期日|本金|", "|---:|---|---:|"]
    lines.extend(f"|{b['days']}|{b['maturity']}|{b['amount']}|" for b in report["closing_buckets"])
    return "\n".join(lines)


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
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
