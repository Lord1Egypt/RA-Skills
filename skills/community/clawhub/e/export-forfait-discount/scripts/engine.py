#!/usr/bin/env python3
"""出口福费廷票据包净收款。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "出口福费廷票据包净收款"
POLICY = "报价差异提示阈值 0.00（拟议 / PENDING_POLICY_PARAM）"
NOTICE = "仅为辅助测算工具，须人工复核，不构成最终审计结论。"
BASE = D("360")
CENT = D("0.01")
ZERO = D("0")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多24位，小数部分最多12位")
    return D(token) or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_number,
                      parse_float=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段必须恰为 {keys}")


def number(obj, key):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.adjusted() >= 24 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 数值无效")
        n = value or ZERO
    else:
        n = parse_number(str(value))
    if key == "yield_rate":
        return n
    if n < ZERO or (key == "face" and not n):
        raise ValueError(f"{key} 不得为负且票面须大于零")
    if key.endswith("_days"):
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须是整数天")
        return n.to_integral_value()
    if n != n.quantize(CENT, rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 金额须为分的整数倍")
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def note_id(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 64 or value != value.strip():
        raise ValueError("票号须为1至64字符且首尾无空白")
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
           or not c.isprintable() for c in value):
        raise ValueError("票号含不可打印字符")
    return value


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, ".2f")


def rounded_ratio(top, bottom):
    # 精确取整分和余数，再用半分表示进位条件，避免循环小数在半分边界误舍入。
    cents, remainder = divmod(abs(top) * D("100"), bottom)
    amount = cents * CENT
    if remainder * D("2") >= bottom:
        amount += D("0.005")
    return money(-amount if top < ZERO else amount)


def calculate(data):
    fields(data, "notes fixed_fees dealer_cash")
    notes = data["notes"]
    if not isinstance(notes, list) or not 1 <= len(notes) <= 1000:
        raise ValueError("notes 须为1至1000张票据的数组")
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fees = number(data, "fixed_fees")
        cash = number(data, "dealer_cash")
        rows, alerts, seen = [], [], set()
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, notes=rows,
                      fixed_fees=money(fees), dealer_cash=money(cash),
                      total_pv=None, net_cash=None, dealer_minus_net=None, alerts=alerts)
        top, bottom = ZERO, D("1")
        for index, item in enumerate(notes, 1):
            fields(item, "note_id face maturity_days grace_days yield_rate")
            ident = note_id(item["note_id"])
            face = number(item, "face")
            days = number(item, "maturity_days")
            grace = number(item, "grace_days")
            rate = number(item, "yield_rate")
            extended = days + grace
            divisor = BASE + rate * extended
            row = dict(note_id=ident, face=money(face), maturity_days=int(days),
                       grace_days=int(grace), extended_days=int(extended),
                       yield_rate=format(rate.normalize(), "f"), pv=None)
            rows.append(row)
            if ident in seen:
                alerts.append(dict(level="CRITICAL", code="DUPLICATE_NOTE",
                                   message=f"第{index}张票号重复"))
            seen.add(ident)
            if divisor <= ZERO:
                alerts.append(dict(level="CRITICAL", code="INVALID_DIVISOR",
                                   message=f"第{index}张折现除数非正"))
                continue
            numerator = face * BASE
            row["pv"] = rounded_ratio(numerator, divisor)
            if not alerts:
                # 每个分母至多50位整数和12位小数，逐项扩大精度，精确累加分式。
                with localcontext() as total_ctx:
                    total_ctx.prec = 96 + index * 64
                    top = top * divisor + numerator * bottom
                    bottom *= divisor
        if alerts:
            return report
        ctx.prec = 96 + len(notes) * 64
        report["total_pv"] = rounded_ratio(top, bottom)
        report["net_cash"] = rounded_ratio(top - fees * bottom, bottom)
        difference = cash - D(report["net_cash"])
        report["dealer_minus_net"] = money(difference)
        if difference:
            alerts.append(dict(level="WARNING", code="CASH_DIFFERENCE",
                               message="交易商报价" + ("高于" if difference > ZERO else "低于") + "净收款，请复核"))
        return report


def build_demo_data():
    return dict(fixed_fees="250.00", dealer_cash="149700.00", notes=[
        dict(note_id="A-01", face=102000, maturity_days=175, grace_days=5, yield_rate="0.04"),
        dict(note_id="B-02", face=50500, maturity_days=87, grace_days=3, yield_rate="0.04"),
        dict(note_id="A-01", face=102000, maturity_days=175, grace_days=5, yield_rate="0.04"),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", r["policy"], "",
             "## 逐票折现", "", "|票号|票面|到期天数|宽限天数|合计天数|年单利率（小数）|现值|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for row in r["notes"]:
        ident = "".join(c if c.isalnum() or c == " " else f"&#{ord(c)};" for c in row["note_id"])
        lines.append(f"|{ident}|{row['face']}|{row['maturity_days']}|{row['grace_days']}|"
                     f"{row['extended_days']}|{row['yield_rate']}|{row['pv'] or '不可计算'}|")
    lines += ["", "## 整包核对", "", f"固定费用 {r['fixed_fees']}，交易商报价 {r['dealer_cash']}。", ""]
    if r["net_cash"] is None:
        lines.append("存在严重冲突，暂停整包汇总及报价比较。")
    else:
        lines.append(f"现值合计 {r['total_pv']}，净收款 **{r['net_cash']}**，报价减净收款 {r['dealer_minus_net']}。")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
