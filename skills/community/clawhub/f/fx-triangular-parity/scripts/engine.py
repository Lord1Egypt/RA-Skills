#!/usr/bin/env python3
"""外汇三角交叉报价偏差核验。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "外汇三角交叉报价偏差核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，须人工复核，不构成最终审计结论或交易建议。未计费用、滑点及成交深度。"
LEGS = ("ab", "bc", "ac")
ZERO = Decimal("0")
CENT = Decimal("0.01")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("报价标识或字段重复")
    return obj


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", token):
        raise ValueError("须为普通十进制数，整数最多 30 位，小数最多 18 位")
    value = Decimal(token)
    return ZERO if value.is_zero() else value


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_token,
                      parse_float=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def positive(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须是十进制数")
    try:
        # Decimal may display small, ordinary JSON fractions in exponent form.
        number = parse_token(format(value, "f") if isinstance(value, Decimal) else str(value))
    except ValueError as exc:
        raise ValueError(f"{key} {exc}") from exc
    if number <= ZERO:
        raise ValueError(f"{key} 必须大于零")
    return number


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象应且仅应包含 " + ", ".join(keys))


def plain(value):
    if value.is_zero():
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def calculate(data):
    fields(data, ("size_a", *LEGS))
    size = positive(data["size_a"], "size_a")
    quotes, prices, currencies = {}, {}, {}
    alerts = []
    report = dict(policy=POLICY, disclaimer=NOTICE, size_a=plain(size),
                  quotes=quotes, synthetic=None, checks=None, alerts=alerts)

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    for leg in LEGS:
        row = data[leg]
        fields(row, ("pair", "bid", "ask"))
        pair = row["pair"]
        if not isinstance(pair, str) or not re.fullmatch("[A-Z]{3}/[A-Z]{3}", pair):
            raise ValueError(f"{leg}.pair 必须为三位大写字母/三位大写字母")
        currencies[leg] = pair.split("/")
        bid = positive(row["bid"], leg + ".bid")
        ask = positive(row["ask"], leg + ".ask")
        prices[leg] = (bid, ask)
        quotes[leg] = dict(pair=pair, bid=plain(bid), ask=plain(ask))
        if bid > ask:
            critical("CROSSED_QUOTE", f"{leg} {pair} 买价高于卖价")

    a, b = currencies["ab"]
    bridge, c = currencies["bc"]
    if bridge != b or currencies["ac"] != [a, c] or len({a, b, c}) != 3:
        critical("CURRENCY_MISMATCH", "须按 A/B、B/C、A/C 同向衔接，三种币种须互异")
    if alerts:
        return report

    with localcontext() as ctx:
        # Three factors of at most 48 digits each, plus room for a carry.
        ctx.prec = 150
        ctx.rounding = ROUND_HALF_UP
        bid = prices["ab"][0] * prices["bc"][0]
        ask = prices["ab"][1] * prices["bc"][1]
        direct_bid, direct_ask = prices["ac"]
        report["synthetic"] = dict(pair=f"{a}/{c}", bid=plain(bid), ask=plain(ask))
        checks = []
        for code, label, gap in (
            ("DIRECT_BID_GAP", "直接买价 − 合成卖价", direct_bid - ask),
            ("SYNTHETIC_BID_GAP", "合成买价 − 直接卖价", bid - direct_ask),
        ):
            amount = (max(ZERO, gap) * size).quantize(CENT, rounding=ROUND_HALF_UP)
            checks.append(dict(code=code, label=label, gap=plain(gap), value_c=format(amount, "f")))
            if gap > ZERO:
                critical(code, f"{label} 为正，毛差额 {amount:.2f} {c}")
        report["checks"] = checks
    return report


def build_demo_data():
    return dict(size_a="100000", ab=dict(pair="AAA/BBB", bid="1.10", ask="1.101"),
                bc=dict(pair="BBB/CCC", bid="7.20", ask="7.201"),
                ac=dict(pair="AAA/CCC", bid="7.93", ask="7.94"))


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"判定参数为 {report['policy']}。A 数量为 {report['size_a']}。",
             "", "## 报价", "", "|来源|货币对|买价|卖价|", "|---|---|---:|---:|"]
    for leg, quote in report["quotes"].items():
        lines.append(f"|{leg}|{quote['pair']}|{quote['bid']}|{quote['ask']}|")
    syn = report["synthetic"]
    if syn:
        lines += [f"|合成|{syn['pair']}|{syn['bid']}|{syn['ask']}|",
                  "", "## 双向核验", "",
                  f"|方向|单位价差（C/A）|正差估值（{syn['pair'][-3:]}）|", "|---|---:|---:|"]
        for row in report["checks"]:
            lines.append(f"|{row['label']}|{row['gap']}|{row['value_c']}|")
    else:
        lines += ["", "报价冲突，暂停合成与估值。"]
    lines += ["", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not report["alerts"]:
        lines.append("未发现正价差或报价冲突。")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重偏差或冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
