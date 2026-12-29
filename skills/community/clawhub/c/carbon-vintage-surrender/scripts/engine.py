#!/usr/bin/env python3
"""碳配额跨期履约与过期损失。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "碳配额跨期履约与过期损失"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计或履约认定。"
ZERO = D("0")


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"对象须且仅含 {names}")


def identifier(value, seen):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("ID 为空、含首尾空白或非法字符")
    if value in seen:
        raise ValueError("同类 ID 重复")
    seen.add(value)
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,30})?", raw):
        raise ValueError("须为普通十进制数，整数最多60位，小数最多30位")
    return D(raw)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    if isinstance(value, D):
        if not value.is_finite() or not -30 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 60:
            raise ValueError("数值超出精度范围")
        n = value
    else:
        n = token(str(value))
    if n < ZERO:
        raise ValueError("吨数、成本和年度不能为负")
    return n or ZERO


def year(value):
    n = number(value)
    if n != n.to_integral_value() or not D("1") <= n <= D("9999"):
        raise ValueError("年度须为 1 至 9999 的整数")
    return int(n)


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # Products have at most 120 integer and 60 fractional digits.
        ctx.prec = 220
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "cutoff obligations lots")
    cutoff = day(data["cutoff"])
    if not isinstance(data["lots"], list) or not isinstance(data["obligations"], list):
        raise ValueError("lots 与 obligations 须为数组")
    lots, dues = [], []
    lot_ids, due_ids = set(), set()
    for row in data["lots"]:
        fields(row, "lot_id valid_from valid_to eligible_years tonnes cost_per_tonne")
        start, end = day(row["valid_from"]), day(row["valid_to"])
        if start > end:
            raise ValueError("有效期倒置")
        years = row["eligible_years"]
        if not isinstance(years, list) or not years:
            raise ValueError("适用年度须为非空数组")
        eligible = {year(y) for y in years}
        if len(eligible) != len(years):
            raise ValueError("适用年度重复")
        lots.append(dict(key=identifier(row["lot_id"], lot_ids), start=start, end=end,
                         years=eligible, left=number(row["tonnes"]), cost=number(row["cost_per_tonne"])))
    lots.sort(key=lambda lot: (lot["end"], lot["key"]))
    for row in data["obligations"]:
        fields(row, "obligation_id due_date year tonnes")
        dues.append((day(row["due_date"]), identifier(row["obligation_id"], due_ids),
                     year(row["year"]), number(row["tonnes"])))

    results, deferred, balances, alerts = [], [], [], []
    gap = expired = loss = ZERO
    for due, key, vintage, amount in sorted(dues):
        item = dict(obligation_id=key, due_date=due.isoformat(), year=vintage, tonnes=fmt(amount))
        if due > cutoff:
            deferred.append(item)
            continue
        need = amount
        draws = []
        for lot in lots:
            if not need:
                break
            if (lot["left"] and lot["start"] <= due <= lot["end"]
                    and vintage in lot["years"]):
                take = min(need, lot["left"])
                lot["left"] -= take
                need -= take
                draws.append(dict(lot_id=lot["key"], tonnes=fmt(take)))
        gap += need
        results.append(dict(**item, allocations=draws, uncovered_tonnes=fmt(need)))
        if need:
            alerts.append(dict(level="CRITICAL", code="UNCOVERED", obligation_id=key))

    for lot in lots:
        unused = lot["left"] if lot["end"] <= cutoff else ZERO
        expired += unused
        loss += unused * lot["cost"]
        balances.append(dict(lot_id=lot["key"], valid_to=lot["end"].isoformat(),
                             unused_tonnes=fmt(lot["left"]), expired_tonnes=fmt(unused),
                             cost_per_tonne=fmt(lot["cost"]), expired_cost=money(unused * lot["cost"])))
        if unused:
            alerts.append(dict(level="WARNING", code="EXPIRED_UNUSED", lot_id=lot["key"]))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, cutoff=cutoff.isoformat(),
                obligations=results, deferred=deferred, lots=balances, alerts=alerts,
                uncovered_tonnes=fmt(gap), expired_tonnes=fmt(expired), expired_cost=money(loss))


def label(key):
    return "".join(c if c.isalnum() or c in " -" else f"&#{ord(c)};" for c in key)


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             f"截至 {r['cutoff']}，缺口 {r['uncovered_tonnes']} 吨，过期 {r['expired_tonnes']} 吨，"
             f"损失 {r['expired_cost']} 元。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **CRITICAL** 义务 {label(a['obligation_id'])} 未足额履约"
                     if a["level"] == "CRITICAL" else f"- **WARNING** 批次 {label(a['lot_id'])} 有过期余量")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 履约明细", "", "|义务|到期日|年度|应缴吨数|批次扣减（吨）|缺口（吨）|",
              "|---|---|---:|---:|---|---:|"]
    for row in r["obligations"] + r["deferred"]:
        draws = "、".join(f"{label(d['lot_id'])} × {d['tonnes']}" for d in row.get("allocations", []))
        lines.append(f"|{label(row['obligation_id'])}|{row['due_date']}|{row['year']}|{row['tonnes']}|"
                     f"{draws or '—'}|{row.get('uncovered_tonnes', '未到期')}|")
    lines += ["", "## 批次结余", "", "|批次|有效期至|未用（吨）|过期（吨）|元/吨|损失（元）|",
              "|---|---|---:|---:|---:|---:|"]
    for b in r["lots"]:
        lines.append(f"|{label(b['lot_id'])}|{b['valid_to']}|{b['unused_tonnes']}|"
                     f"{b['expired_tonnes']}|{b['cost_per_tonne']}|{b['expired_cost']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(cutoff="2026-06-30", obligations=[
        dict(obligation_id="D1", due_date="2025-06-30", year=2024, tonnes=80),
        dict(obligation_id="D2", due_date="2026-06-30", year=2025, tonnes=50)],
        lots=[dict(lot_id="A", valid_from="2025-01-01", valid_to="2025-12-31",
                   eligible_years=[2024], tonnes=90, cost_per_tonne="62.75"),
              dict(lot_id="B", valid_from="2025-02-01", valid_to="2026-06-30",
                   eligible_years=[2024, 2025], tonnes=45, cost_per_tonne="68.32")])


def unique(pairs):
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
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="有严重缺口时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=token, parse_int=token,
            parse_constant=token, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
