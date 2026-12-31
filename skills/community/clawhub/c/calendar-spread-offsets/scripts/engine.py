#!/usr/bin/env python3
"""跨期价差保证金配对核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨期价差保证金配对核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计或结算依据。"
ZERO = D("0")
CENT = D("0.01")


def demo():
    return {
        "positions": [
            {"month": "2030-01", "lots": 6, "outright": 100},
            {"month": "2030-02", "lots": -2, "outright": 110},
            {"month": "2030-03", "lots": -1, "outright": 120},
            {"month": "2030-04", "lots": -2, "outright": 130},
        ],
        "pairs": [
            {"near": "2030-01", "far": "2030-02", "spread": 50},
            {"near": "2030-01", "far": "2030-03", "spread": 220},
            {"near": "2030-01", "far": "2030-04", "spread": 240},
        ],
    }


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or len(token) > 50:
        raise ValueError("禁止科学计数法或过长数值")
    return D(token)


def invalid_constant(token):
    raise ValueError("禁止非有限数值")


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=invalid_constant,
                      object_pairs_hook=unique_object)


def fields(row, keys):
    if not isinstance(row, dict) or row.keys() != set(keys.split()):
        raise ValueError(f"对象必须且仅能包含 {keys}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (D, int, str)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError(f"{key} 格式无效，整数部分最多 30 位，小数部分最多 18 位")
    n = D(raw)
    if key == "lots":
        if n != n.to_integral_value():
            raise ValueError("合约手数必须为整数")
        return n.to_integral_value() if n else ZERO
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def month(value):
    if (not isinstance(value, str) or
            not re.fullmatch(r"(?!0000)[0-9]{4}-(?:0[1-9]|1[0-2])", value)):
        raise ValueError("月份须为有效的 YYYY-MM")
    return value


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def calculate(data):
    with localcontext() as ctx:
        # Two 30-digit factors, at most 119988 months and 18 fractional digits.
        ctx.prec = 90
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "positions pairs")
    if not isinstance(data["positions"], list) or not data["positions"]:
        raise ValueError("positions 必须为非空数组")
    if not isinstance(data["pairs"], list):
        raise ValueError("pairs 必须为数组")

    initial, rates = {}, {}
    gross = ZERO
    for row in data["positions"]:
        fields(row, "month lots outright")
        m = month(row["month"])
        if m in initial:
            raise ValueError("持仓月份重复")
        initial[m] = number(row["lots"], "lots")
        rates[m] = number(row["outright"], "outright")
        gross += abs(initial[m]) * rates[m]

    remaining = initial.copy()
    seen = set()
    matches, alerts = [], []
    spread_total = matched = ZERO
    for row in data["pairs"]:
        fields(row, "near far spread")
        a, b = month(row["near"]), month(row["far"])
        if a >= b or a not in initial or b not in initial:
            raise ValueError("需指定已列持仓月份，且 near 早于 far")
        if (a, b) in seen:
            raise ValueError("配对重复")
        seen.add((a, b))
        rate = number(row["spread"], "spread")
        x, y = remaining[a], remaining[b]
        qty = ZERO
        if x < ZERO < y or y < ZERO < x:
            qty = min(abs(x), abs(y))
            signed = qty.copy_sign(x)
            remaining[a] -= signed
            remaining[b] += signed
            combined = rates[a] + rates[b]
            if rate >= combined:
                higher = rate > combined
                alerts.append(dict(near=a, far=b, level="CRITICAL" if higher else "WARN",
                                   code="EXCESS_MARGIN" if higher else "NO_SAVINGS",
                                   message="价差保证金高于两腿合计" if higher else "配对未节省保证金"))
        charge = qty * rate
        matched += qty
        spread_total += charge
        matches.append(dict(near=a, far=b, matched_lots=str(qty), margin=money(charge)))

    residual = ZERO
    positions = []
    for m, lots in remaining.items():
        charge = abs(lots) * rates[m]
        residual += charge
        positions.append(dict(month=m, lots=str(initial[m]), remaining_lots=str(lots),
                              margin=money(charge)))
    total = spread_total + residual
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, matches=matches,
                positions=positions, matched_lots=str(matched), gross_margin=money(gross),
                spread_margin=money(spread_total), residual_margin=money(residual),
                total_margin=money(total), savings=money(gross - total), alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"配对顺序、费额和预警规则均为{POLICY}。金额单位为元。",
             "", "## 核算汇总", "",
             f"配对 {r['matched_lots']} 手，配对前 {r['gross_margin']}，节省 {r['savings']}。",
             f"价差保证金 {r['spread_margin']}，剩余单边保证金 {r['residual_margin']}，"
             f"合计 {r['total_margin']}。", "", "## 按优先顺序配对", "",
             "|近月|远月|配对手数|价差保证金|", "|---|---|---:|---:|"]
    lines.extend("|{near}|{far}|{matched_lots}|{margin}|".format(**row) for row in r["matches"])
    lines += ["", "## 月度持仓", "", "|月份|原手数|剩余手数|单边保证金|", "|---|---:|---:|---:|"]
    lines.extend("|{month}|{lots}|{remaining_lots}|{margin}|".format(**row) for row in r["positions"])
    lines += ["", "## 风险提示", ""]
    lines.extend("- **{level}** {code} {near} / {far}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load_data(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
