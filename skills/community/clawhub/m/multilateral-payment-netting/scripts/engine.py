#!/usr/bin/env python3
"""集团多边净额清算与划款编排。"""

import argparse
import heapq
import json
import re
import sys
from datetime import date
from decimal import Context, Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "集团多边净额清算与划款编排"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，不构成最终审计结论或付款授权，不执行划款。"
ZERO = Decimal("0")
ONE = Decimal("1")
MAX_MINOR_DIGITS = 1_000_000


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return Decimal(raw)


def parse_json(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def check_range(n, field):
    if n and n.adjusted() >= MAX_MINOR_DIGITS:
        raise ValueError(f"{field} 整数部分不得超过 {MAX_MINOR_DIGITS} 位")


def minor(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制金额")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{field} 仅接受普通十进制格式")
    n = Decimal(value)
    if not n.is_finite() or n < ZERO or n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{field} 必须是非负整数")
    check_range(n, field)
    return ZERO if not n else n.quantize(ONE, rounding=ROUND_HALF_UP)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]+", value):
        raise ValueError("ID 仅限字母、数字、下划线、点和短横线")
    return value


def currency(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Z]{3}", value):
        raise ValueError("币种需为三位大写英文字母")
    return value


def validate(data):
    fields(data, "parties obligations", "limits_minor")
    for key in ("parties", "obligations"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 必须为非空数组")
    parties = {identifier(p) for p in data["parties"]}
    if len(parties) != len(data["parties"]):
        raise ValueError("参与方 ID 重复")
    limits = data.get("limits_minor", {})
    if not isinstance(limits, dict):
        raise ValueError("limits_minor 必须为对象")
    rows = []
    seen = set()
    for row in data["obligations"]:
        fields(row, "id payer payee currency value_date amount_minor")
        key = identifier(row["id"])
        if key in seen:
            raise ValueError("义务 ID 重复")
        seen.add(key)
        payer, payee = identifier(row["payer"]), identifier(row["payee"])
        if payer == payee or not {payer, payee} <= parties:
            raise ValueError(f"{key} 存在自交易或未登记参与方")
        day = row["value_date"]
        if not isinstance(day, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("value_date 格式应为 YYYY-MM-DD")
        date.fromisoformat(day)
        rows.append(((day, currency(row["currency"])), payer, payee, row["amount_minor"]))
    return rows, {currency(k): v for k, v in sorted(limits.items())}


def settle(group, rows, limit):
    balances = {}
    gross = ZERO
    for payer, payee, value in rows:
        gross += value
        check_range(gross, "gross_minor")
        balances[payer] = balances.get(payer, ZERO) - value
        balances[payee] = balances.get(payee, ZERO) + value

    # 两个最小堆均以负的剩余绝对额为首键，ID 为次键。
    debtors = [(v, p) for p, v in balances.items() if v < ZERO]
    creditors = [(-v, p) for p, v in balances.items() if v > ZERO]
    heapq.heapify(debtors)
    heapq.heapify(creditors)
    transfers = []
    total = ZERO
    while debtors and creditors:
        debt, payer = heapq.heappop(debtors)
        credit, payee = heapq.heappop(creditors)
        amount = min(-debt, -credit)
        level = "OK"
        if limit is not None and amount >= limit:
            level = "WARNING" if amount == limit else "CRITICAL"
        transfers.append(dict(payer=payer, payee=payee, amount_minor=str(amount), level=level))
        total += amount
        if debt + amount:
            heapq.heappush(debtors, (debt + amount, payer))
        if credit + amount:
            heapq.heappush(creditors, (credit + amount, payee))
    if debtors or creditors or total > gross:
        raise ValueError("分组金额不守恒")
    return dict(value_date=group[0], currency=group[1], gross_minor=str(gross),
                transfer_minor=str(total), avoided_minor=str(gross - total),
                net_minor={p: str(balances[p]) for p in sorted(balances)}, transfers=transfers)


def calculate(data):
    rows, raw_limits = validate(data)
    # 每次累加后立即校验，两个合规整数相加最多多一位。净额绝对值和划款合计均不超过 gross。
    with localcontext(Context(prec=MAX_MINOR_DIGITS + 1, Emax=MAX_MINOR_DIGITS,
                              rounding=ROUND_HALF_UP)):
        limits = {k: minor(v, "limits_minor") for k, v in raw_limits.items()}
        groups = {}
        for group, payer, payee, raw in rows:
            amount = minor(raw, "amount_minor")
            if not amount:
                raise ValueError("amount_minor 必须为正整数")
            groups.setdefault(group, []).append((payer, payee, amount))
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                    limits_minor={k: str(v) for k, v in limits.items()},
                    groups=[settle(k, groups[k], limits.get(k[1])) for k in sorted(groups)])


def build_demo_data():
    entries = [
        ("A", "B", "CNY", "2026-06-01", "92000"),
        ("B", "C", "CNY", "2026-06-01", "50000"),
        ("C", "A", "CNY", "2026-06-01", "10000"),
        ("B", "A", "CNY", "2026-06-02", "40000"),
        ("C", "B", "USD", "2026-06-01", "7500"),
    ]
    return dict(parties=["A", "B", "C"], limits_minor={"CNY": "40000"},
                obligations=[dict(id=f"O{i}", payer=p, payee=q, currency=c,
                                  value_date=d, amount_minor=a)
                             for i, (p, q, c, d, a) in enumerate(entries)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"单笔上限为{POLICY}。金额均为币种最小单位。",
             "达到上限标记 WARNING，超过上限标记 CRITICAL。"]
    for g in report["groups"]:
        code = g["currency"]
        limit = report["limits_minor"].get(code, "未配置")
        lines += ["", f"## {g['value_date']} · {code}", "",
                  f"原始应付合计 {g['gross_minor']}，拟划款合计 {g['transfer_minor']}，"
                  f"减少现金划付 {g['avoided_minor']}。单笔上限 {limit}。", "",
                  "|参与方|净额（正收负付）|", "|---|---:|"]
        lines.extend(f"|`{p}`|{v}|" for p, v in g["net_minor"].items())
        lines += ["", "### 拟议划款", ""]
        if not g["transfers"]:
            lines.append("已全额抵销，无需划款。")
            continue
        lines += ["|付款方|收款方|金额|级别|", "|---|---|---:|---|"]
        lines.extend(f"|`{t['payer']}`|`{t['payee']}`|{t['amount_minor']}|{t['level']}|"
                     for t in g["transfers"])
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
    parser.add_argument("--strict-exit", action="store_true", help="出现 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(t["level"] == "CRITICAL" for g in report["groups"] for t in g["transfers"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
