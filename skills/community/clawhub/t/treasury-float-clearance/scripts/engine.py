#!/usr/bin/env python3
"""收款清算浮款损失归因。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, Inexact, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "收款清算浮款损失归因"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供资金成本归因辅助分析，不构成最终审计结论。"
ZERO = D(0)
CENT = D("0.01")
FIELDS = {"id", "amount", "receipt_date", "deposit_date", "availability_date"}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def parse_number(token):
    # Decimal 转换会丢弃前导零，先按原文限制两部分的位数。
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("须为普通十进制数，最多 30 位整数和 18 位小数")
    return D(token)


def load_json(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 要求十进制数")
    n = parse_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO or n.as_tuple().exponent > 0:
        raise ValueError(f"{field} 要求非负普通十进制数")
    if n.adjusted() >= 30 or n.as_tuple().exponent < -18:
        raise ValueError(f"{field} 最多 30 位整数和 18 位小数")
    return n if n else ZERO


def calendar_day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    with localcontext() as ctx:
        ctx.traps[Inexact] = False
        rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
        return rounded if rounded else D("0.00")


class ReconciliationConflict(ValueError):
    """未舍入的分段成本与区间成本不一致。"""


def reconcile(deposit, clearing, total):
    if deposit + clearing != total:
        raise ReconciliationConflict("未舍入分段成本与区间成本冲突")
    a, b, t = map(money, (deposit, clearing, total))
    return dict(deposit_cost=str(a), clearing_cost=str(b), total_cost=str(t),
                rounding_delta=str(t - a - b), reconciled=True)


def calculate(data):
    required = {"receipts", "daily_rates"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"delay_limit_days"}:
        raise ValueError("顶层字段缺失或多余")
    if not isinstance(data["receipts"], list) or not data["receipts"]:
        raise ValueError("receipts 须为非空数组")
    if not isinstance(data["daily_rates"], dict):
        raise ValueError("daily_rates 须为日期到日利率的映射")
    rates = {calendar_day(k): number(v, "daily_rates") for k, v in data["daily_rates"].items()}
    limit = number(data.get("delay_limit_days", 2), "delay_limit_days")
    if limit != limit.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError("延迟阈值须为整数天")
    seen = set()
    rows = []
    with localcontext() as ctx:
        # 两个 48 位有效数相乘，再给日期跨度和批次累加留出余量。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        ctx.traps[Inexact] = True
        deposits = clearings = totals = ZERO
        for item in data["receipts"]:
            if not isinstance(item, dict) or item.keys() != FIELDS:
                raise ValueError("收款字段缺失或多余")
            key = item["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_.-]{1,64}", key):
                raise ValueError("收款标识无效")
            if key in seen:
                raise ValueError("收款标识重复")
            seen.add(key)
            amount = number(item["amount"], "amount")
            start, mid, end = (calendar_day(item[k]) for k in
                               ("receipt_date", "deposit_date", "availability_date"))
            if not start <= mid <= end:
                raise ValueError(f"{key} 收款、存入、可用日期逆序")
            deposit = clearing = rate_sum = ZERO
            day = start
            while day < end:
                if day not in rates:
                    raise ValueError(f"{key} 缺少 {day} 日利率")
                rate = rates[day]
                rate_sum += rate
                if day < mid:
                    deposit += amount * rate
                else:
                    clearing += amount * rate
                day += timedelta(days=1)
            total = amount * rate_sum
            deposits += deposit
            clearings += clearing
            totals += total
            days = D((end - start).days)
            status = "CRITICAL" if days > limit else "WARNING" if days == limit else "OK"
            rows.append(dict(item, amount=plain(amount), deposit_days=(mid - start).days,
                             clearing_days=(end - mid).days, total_days=int(days), status=status,
                             **reconcile(deposit, clearing, total)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, delay_limit_days=int(limit),
                    receipts=rows, summary=reconcile(deposits, clearings, totals))


def build_demo_data():
    return dict(daily_rates={"2026-04-01": "0.0002", "2026-04-02": "0.0003",
                             "2026-04-03": "0.0001"},
                receipts=[dict(id=key, amount=amount, receipt_date="2026-04-01",
                               deposit_date="2026-04-02", availability_date=end)
                          for key, amount, end in [("A", "8000", "2026-04-02"),
                                                   ("B", "25000", "2026-04-03"),
                                                   ("C", "100000", "2026-04-04")]])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"总延迟阈值为 {report['delay_limit_days']} 天（{POLICY}）。达到预警，超过为严重。",
             "", "## 逐笔归因（元，按自然日计至可用日前一天）", "",
             "|标识|收款日|存入日|可用日|金额|存入天数|清算天数|总天数|存入成本|清算成本|尾差|总成本|状态|",
             "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in report["receipts"]:
        lines.append("|`{id}`|{receipt_date}|{deposit_date}|{availability_date}|{amount}|"
                     "{deposit_days}|{clearing_days}|{total_days}|{deposit_cost}|{clearing_cost}|"
                     "{rounding_delta}|{total_cost}|{status}|".format(**r))
    lines += ["", "## 成本核对", "",
              "逐笔及汇总未舍入成本核对一致。汇总按原值累加后舍入。",
              "存入 {deposit_cost} + 清算 {clearing_cost} + 尾差 ({rounding_delta}) "
              "= 不可用资金成本 {total_cost} 元。".format(**report["summary"])]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重延迟或成本核对冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except ReconciliationConflict as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in report["receipts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
