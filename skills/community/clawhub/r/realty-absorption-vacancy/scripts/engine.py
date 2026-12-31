#!/usr/bin/env python3
"""物业净吸纳与空置变动核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "物业净吸纳与空置变动核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
AREAS = ("opening_stock", "opening_occupied", "deliveries", "delivered_occupied",
         "withdrawals", "withdrawn_occupied", "move_ins", "move_outs")
CHECK = "reported_closing_vacancy"
ZERO = D("0")


def number_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制面积，整数最多30位，小数最多12位")
    return D(token)


def area(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为非负十进制面积")
    n = value if isinstance(value, D) else number_token(str(value))
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 30
            or not -12 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 面积无效")
    return n or ZERO


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_data(raw):
    return json.loads(raw, parse_int=number_token, parse_float=number_token,
                      parse_constant=number_token, object_pairs_hook=unique_object)


def reconcile(row, alerts):
    name = row["id"]
    stock, occupied, added, leased, removed, lost, incoming, outgoing = (
        area(row[k], k) for k in AREAS)
    for label, total, used in (("期初", stock, occupied), ("交付", added, leased),
                               ("撤出", removed, lost)):
        if used > total:
            raise ValueError(f"{name} {label}占用面积超过对应总面积")

    opening_vacant = stock - occupied
    supply = added - removed
    closing_stock = stock + supply
    available_used = occupied + leased - lost
    available_empty = opening_vacant + (added - leased) - (removed - lost)
    if min(available_used, available_empty) < ZERO:
        raise ValueError(f"{name} 撤出后占用或空置余额为负")
    if outgoing > available_used or incoming > available_empty + outgoing:
        raise ValueError(f"{name} 迁出或迁入超过可用面积")

    absorption = (leased - lost) + (incoming - outgoing)
    closing_used = available_used - outgoing + incoming
    closing_empty = closing_stock - closing_used
    change = closing_empty - opening_vacant
    expected = supply - absorption
    if change != expected or closing_used - occupied != absorption:
        raise ValueError(f"{name} 面积勾稽失败")

    rate = None
    if closing_stock:
        rate = plain((closing_empty * D("100") / closing_stock).quantize(
            D("0.01"), rounding=ROUND_HALF_UP))
    else:
        alerts.append(dict(id=name, level="WARNING", code="ZERO_STOCK",
                           message="期末存量为零，空置率不适用"))

    reported = gap = None
    if CHECK in row:
        value = area(row[CHECK], CHECK)
        reported = plain(value)
        gap = plain(value - closing_empty)
        if value != closing_empty:
            alerts.append(dict(id=name, level="CRITICAL", code="VACANCY_CONFLICT",
                               message=f"上报空置 {reported}，核算 {plain(closing_empty)}，差额 {gap}"))
    return dict(id=name, opening_vacancy=plain(opening_vacant),
                net_supply=plain(supply), net_absorption=plain(absorption),
                closing_stock=plain(closing_stock), closing_occupied=plain(closing_used),
                closing_vacancy=plain(closing_empty), vacancy_change=plain(change),
                supply_less_absorption=plain(expected), closing_vacancy_pct=rate,
                reported_closing_vacancy=reported, report_gap=gap)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"properties"}:
        raise ValueError("顶层仅允许 properties")
    rows = data["properties"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("properties 须为非空数组")
    results, alerts, seen = [], [], set()
    required = {"id", *AREAS}
    with localcontext() as ctx:
        # 42 位有效输入加进位，并为百分比除法保留足够的保护位。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or not required <= row.keys() <= required | {CHECK}:
                raise ValueError("物业字段缺失或多余")
            name = row["id"]
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", name):
                raise ValueError("物业 id 格式无效")
            if name in seen:
                raise ValueError("物业 id 重复")
            seen.add(name)
            results.append(reconcile(row, alerts))
    return dict(skill_id="562_realty_absorption_vacancy", policy=POLICY,
                disclaimer=NOTICE, results=results, alerts=alerts)


def build_demo_data():
    base = dict(id="单元甲", opening_stock=10000, opening_occupied=8000,
                deliveries=1200, delivered_occupied=700, withdrawals=200,
                withdrawn_occupied=100, move_ins=600, move_outs=300)
    return {"properties": [base, dict(base, id="单元乙", move_outs=800,
                                    reported_closing_vacancy=2400),
                           dict(base, id="单元丙", deliveries=0, delivered_occupied=0,
                                withdrawals=10000, withdrawn_occupied=8000,
                                move_ins=0, move_outs=0)]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, f"未确认限值为{POLICY}。面积单位为平方米。",
             "", "## 期末余额与变动", "",
             "|物业|期初空置|净供应|净吸纳|期末存量|期末占用|期末空置|空置变动|净供应减净吸纳|期末空置率|上报空置|上报差额|",
             "|---|" + "---:|" * 11]
    for r in report["results"]:
        pct = r["closing_vacancy_pct"]
        rate = "不适用" if pct is None else pct + "%"
        lines.append(f"|`{r['id']}`|{r['opening_vacancy']}|{r['net_supply']}|{r['net_absorption']}|"
                     f"{r['closing_stock']}|{r['closing_occupied']}|{r['closing_vacancy']}|"
                     f"{r['vacancy_change']}|{r['supply_less_absorption']}|{rate}|"
                     f"{r[CHECK] or '—'}|{r['report_gap'] or '—'}|")
    lines.extend(["", "## 核对提示", ""])
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="上报冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else read_data(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
