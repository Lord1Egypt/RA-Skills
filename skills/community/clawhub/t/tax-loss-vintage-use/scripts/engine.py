#!/usr/bin/env python3
"""亏损结转到期抵扣排程。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "亏损结转到期抵扣排程"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或申报依据。期限、比例与结果须人工复核。"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def number(value, key, places=2):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1," + str(places) + r"})?", token):
        raise ValueError(f"{key} 需普通十进制，整数最多30位，小数最多{places}位")
    n = Decimal(token)
    return n if n else ZERO


def year(value, key):
    n = number(value, key, 12)
    if n != n.to_integral_value() or not 1 <= n <= 9999:
        raise ValueError(f"{key} 须为1至9999的整年")
    return int(n)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须且仅为 {names}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class NumericToken(str):
    """Keep JSON number spelling distinct from text IDs."""


def decimal_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    # Preserve the original spelling even for small fractions and negative zero.
    return NumericToken(token)


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
                      parse_int=decimal_token, parse_constant=decimal_token,
                      object_pairs_hook=unique_object)


def money(n):
    return format((n or ZERO).quantize(CENT, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return schedule(data)


def schedule(data):
    fields(data, "lots years")
    for key in ("lots", "years"):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= 1000:
            raise ValueError(f"{key} 需要1至1000条记录")

    alerts = []
    report = dict(policy=POLICY, disclaimer=NOTICE, alerts=alerts, years=[], lots=[], totals=None)
    seen = set()
    lots = []
    for row in data["lots"]:
        fields(row, "lot_id vintage last_usable_year amount")
        key = row["lot_id"]
        if type(key) is not str or not re.fullmatch(r"[\w.-]{1,64}", key):
            raise ValueError("lot_id 必须为1至64个字母、汉字、数字、下划线、点或短横线")
        if key in seen:
            alerts.append(dict(level="CRITICAL", code="DUPLICATE_LOT", message=f"批次 {key} 重复"))
        seen.add(key)
        start = year(row["vintage"], "vintage")
        last = year(row["last_usable_year"], "last_usable_year")
        amount = number(row["amount"], "amount")
        if last < start or amount <= ZERO:
            raise ValueError("末年不得早于起始年，亏损金额须为正")
        lots.append((last, start, key, amount))

    periods = []
    for row in data["years"]:
        fields(row, "year profit cap_ratio")
        y = year(row["year"], "year")
        if periods and y <= periods[-1][0]:
            raise ValueError("年度必须严格递增")
        profit = number(row["profit"], "profit")
        ratio = number(row["cap_ratio"], "cap_ratio", 12)
        if not ZERO <= ratio <= Decimal("1"):
            alerts.append(dict(level="CRITICAL", code="INVALID_CAP_RATIO",
                               message=f"{y} 年抵扣比例 {ratio:f} 超出 [0,1]"))
        periods.append((y, profit, ratio))
    if alerts:
        return report

    lots.sort()
    balances = {key: amount for _, _, key, amount in lots}
    losses = {}
    for y, profit, ratio in periods:
        cap = (max(ZERO, profit) * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
        room = cap
        expired = ZERO
        allocations = []
        for last, start, key, _ in lots:
            balance = balances[key]
            if not balance or y < start:
                continue
            if y > last:
                expired += balance
                losses[key] = balance
                balances[key] = ZERO
                alerts.append(dict(level="CRITICAL", code="EXPIRED_LOSS",
                                   message=f"{y} 年发现批次 {key} 超过末年 {last}，失效 {money(balance)} 元"))
            elif room:
                used = min(room, balance)
                room -= used
                balances[key] -= used
                allocations.append(dict(lot_id=key, used=money(used)))
        report["years"].append(dict(year=y, profit=money(profit), cap_ratio=format(ratio.normalize(), "f"),
                                    cap=money(cap), used=money(cap - room), expired=money(expired),
                                    allocations=allocations))

    end = periods[-1][0]
    original = stranded = remaining = ZERO
    for last, start, key, amount in lots:
        balance = balances[key]
        lost = losses.get(key, ZERO)
        used = amount - balance - lost
        if end == last and balance:
            alerts.append(dict(level="WARNING", code="LAST_YEAR_BALANCE",
                               message=f"批次 {key} 末年 {last} 尚余 {money(balance)} 元"))
        original += amount
        stranded += lost
        remaining += balance
        report["lots"].append(dict(lot_id=key, vintage=start, last_usable_year=last,
                                   amount=money(amount), used=money(used), stranded=money(lost),
                                   remaining=money(balance)))
    report["totals"] = dict(amount=money(original), used=money(original - stranded - remaining),
                            stranded=money(stranded), remaining=money(remaining))
    return report


def build_demo_data():
    return dict(lots=[dict(lot_id="A", vintage=2021, last_usable_year=2025, amount=80000),
                      dict(lot_id="B", vintage=2023, last_usable_year=2026, amount=50000)],
                years=[dict(year=2025, profit=100000, cap_ratio="0.6"),
                       dict(year=2026, profit=30000, cap_ratio="1")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"期限与比例均为{POLICY}。金额单位为元。", NOTICE, "", "## 风险提示", ""]
    for a in report["alerts"]:
        # Lot alerts use “批次 <ID> ”. Valid IDs contain neither spaces nor backticks.
        message = re.sub(r"批次 (\S+)", r"批次 `\1`", a["message"], count=1)
        lines.append(f"- **{a['level']}** {a['code']}　{message}")
    if not report["alerts"]:
        lines.append("无预警。")
    t = report["totals"]
    if t is None:
        return "\n".join(lines + ["", "存在参数冲突，暂停排程。"])
    lines += ["", "## 抵扣汇总", "",
              f"原额 {t['amount']}，已抵扣 {t['used']}，失效损失 {t['stranded']}，期末余额 {t['remaining']}。",
              "", "## 年度排程", "", "|年度|利润|比例|上限|抵扣|失效|抵扣明细|", "|---|---:|---:|---:|---:|---:|---|"]
    for r in report["years"]:
        detail = "、".join(f"`{a['lot_id']}` 计 {a['used']}" for a in r["allocations"]) or "无"
        lines.append(f"|{r['year']}|{r['profit']}|{r['cap_ratio']}|{r['cap']}|{r['used']}|{r['expired']}|{detail}|")
    lines += ["", "## 批次余额", "", "|批次|起始年|末年|原额|抵扣|失效|余额|", "|---|---|---|---:|---:|---:|---:|"]
    for r in report["lots"]:
        lines.append(f"|`{r['lot_id']}`|{r['vintage']}|{r['last_usable_year']}|{r['amount']}|"
                     f"{r['used']}|{r['stranded']}|{r['remaining']}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
