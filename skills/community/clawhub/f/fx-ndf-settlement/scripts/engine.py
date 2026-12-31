#!/usr/bin/env python3
"""无本金交割汇兑差额核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "无本金交割汇兑差额核算"
QUOTE = "local_per_settlement"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或付款指令。"


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数值无效")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", str(value)):
        raise ValueError(f"{key} 仅接受普通十进制，整数最多36位，小数最多18位")
    n = D(value)
    return n if n else D(0)


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(text):
    return json.loads(text, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段缺失或多余，应恰含 {names}")


def amount(value, unit):
    rounded = value.quantize(unit, rounding=ROUND_HALF_UP)
    return rounded if rounded else rounded.copy_abs()


def settle(row, seen):
    fields(row, "id quote_unit side notional contracted_rate fixing booked_cash precision")
    ref = row["id"]
    if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ref):
        raise ValueError("id 须为1至64位英文字母、数字、下划线或短横线")
    if ref in seen:
        raise ValueError(f"重复 id {ref}")
    seen.add(ref)
    if row["quote_unit"] != QUOTE:
        raise ValueError("两项汇率均须按每单位结算币对应的本币数报价")
    side = row["side"]
    if side not in ("long", "short"):
        raise ValueError("side 仅接受 long 或 short")
    p = number(row["precision"], "precision")
    if not 0 <= p <= 18 or p != p.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError("precision 须为0至18的整数")
    unit = D(1).scaleb(-int(p))
    n, k, s = (number(row[key], key) for key in ("notional", "contracted_rate", "fixing"))
    if min(n, k, s) <= 0:
        raise ValueError("本金、合约汇率和定盘汇率必须为正")
    booked = amount(number(row["booked_cash"], "booked_cash"), unit)
    contracted = n / k
    fixing_units = n / s
    # 通分后只做一次除法，避免循环小数相减导致半分边界偏移。
    net = n * (s - k) / (k * s)
    cash = amount(net if side == "long" else -net, unit)
    difference = amount(cash - booked, unit)
    return dict(id=ref, side=side, precision=int(p),
                contracted_units=format(amount(contracted, unit), "f"),
                fixing_units=format(amount(fixing_units, unit), "f"),
                signed_cash=format(cash, "f"), booked_cash=format(booked, "f"),
                difference=format(difference, "f"),
                status="CRITICAL" if difference else "OK")


def calculate(data):
    fields(data, "trades")
    trades = data["trades"]
    if not isinstance(trades, list) or not trades:
        raise ValueError("trades 须为非空数组")
    seen = set()
    with localcontext() as ctx:
        # 同乘 10^18 后每个输入至多54位，通分分母至多108位；
        # 预留54位整数、18位小数及超过108位保护精度。
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        rows = [settle(row, seen) for row in trades]
    return dict(policy=POLICY, disclaimer=NOTICE, quote_unit=QUOTE, trades=rows,
                critical_count=sum(row["status"] == "CRITICAL" for row in rows))


def build_demo_data():
    base = dict(notional="720000", contracted_rate="7.20", fixing="7.25",
                quote_unit=QUOTE, precision=2)
    return dict(trades=[dict(base, id="A", side="long", booked_cash="689.66"),
                        dict(base, id="B", side="short", booked_cash="689.66")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"核对规则（{report['policy']}）：按指定精度核对，差额非零即冲突。",
             "汇率为每单位结算币对应的本币数。结算币收款为正，付款为负。",
             "", f"## 逐笔核对（冲突 {report['critical_count']} 笔）", "",
             "|编号|结算币方向|小数位|合约折算|定盘折算|核算额|入账额|核算减入账|状态|",
             "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in report["trades"]:
        side = "多头" if r["side"] == "long" else "空头"
        lines.append(f"|`{r['id']}`|{side}|{r['precision']}|{r['contracted_units']}|"
                     f"{r['fixing_units']}|{r['signed_cash']}|{r['booked_cash']}|"
                     f"{r['difference']}|{r['status']}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="核对冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
