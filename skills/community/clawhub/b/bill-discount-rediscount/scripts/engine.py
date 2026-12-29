#!/usr/bin/env python3
"""贸易票据贴现与转贴现利差测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "贸易票据贴现与转贴现利差"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或交易建议。"
FIELDS = {"id", "face_value", "purchase_date", "resale_date", "maturity_date",
          "purchase_rate", "resale_rate", "purchase_basis", "resale_basis", "fees"}


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 24 位，小数最多 12 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数值无效")
        value = format(value, "f")
    n = decimal_token(str(value))
    if n < 0:
        raise ValueError(f"{key} 不得为负")
    if key in ("face_value", "fees") and n != n.quantize(D("0.01"), rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须精确到分")
    if key == "face_value" and not n:
        raise ValueError("面额必须为正")
    if key.endswith("_basis") and (not n or n != n.to_integral_value()):
        raise ValueError(f"{key} 必须为正整数")
    return n or D(0)


def read_date(row, key):
    value = row[key]
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"{key} 日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def fixed(value, unit="0.01"):
    amount = value.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(amount if amount else amount.copy_abs(), "f")


def price_terms(row, leg, face, days):
    basis = number(row, leg + "_basis")
    rate = number(row, leg + "_rate")
    numerator = face * (basis - rate * days)
    if numerator <= 0:
        raise ValueError(f"{leg} 价格必须为正")
    return numerator, basis


def evaluate(row):
    purchase, resale, maturity = (read_date(row, key) for key in
                                  ("purchase_date", "resale_date", "maturity_date"))
    if not purchase < resale < maturity:
        raise ValueError("必须满足买入日 < 转售日 < 到期日")
    pd = D((maturity - purchase).days)
    rd = D((maturity - resale).days)
    hold = pd - rd
    face = number(row, "face_value")
    fees = number(row, "fees")
    p, pb = price_terms(row, "purchase", face, pd)
    r, rb = price_terms(row, "resale", face, rd)

    # 先通分再判断盈亏，避免循环小数相减造成保本误报。
    net = r * pb - p * rb - fees * pb * rb
    spread = net / (pb * rb)
    annual = net * D(365) / (p * rb * hold)
    status = "CRITICAL" if net < 0 else "WARNING" if not net else "OK"
    return dict(id=row["id"], face_value=fixed(face), purchase_days=int(pd),
                resale_days=int(rd), holding_days=int(hold), purchase_price=fixed(p / pb),
                resale_price=fixed(r / rb), fees=fixed(fees), net_spread=fixed(spread),
                simple_yield=fixed(annual, "0.00000001"), status=status)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"bills"}:
        raise ValueError("顶层应仅含 bills")
    if not isinstance(data["bills"], list) or not data["bills"]:
        raise ValueError("bills 应为非空数组")
    seen = set()
    results = []
    with localcontext() as ctx:
        # 两个基数、面额及利率的乘积和最终除法均留足保护位。
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        for i, row in enumerate(data["bills"], 1):
            if not isinstance(row, dict) or row.keys() != FIELDS:
                raise ValueError(f"第 {i} 条票据字段缺失或多余")
            ident = row["id"]
            if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident):
                raise ValueError(f"第 {i} 条票据 ID 无效")
            if ident in seen:
                raise ValueError(f"第 {i} 条票据 ID 重复")
            seen.add(ident)
            try:
                results.append(evaluate(row))
            except ValueError as exc:
                raise ValueError(f"第 {i} 条票据，{exc}") from exc
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    base = dict(face_value="1000000", purchase_date="2026-01-01",
                resale_date="2026-01-31", maturity_date="2026-04-01",
                purchase_rate="0.036", resale_rate="0.036",
                purchase_basis=360, resale_basis=360)
    return {"bills": [dict(base, id="A", fees=500), dict(base, id="B", fees=3000),
                      dict(base, id="C", fees=3200)]}


def render_markdown(report):
    lines = [f"# {report['title']}", "", report["disclaimer"], "",
             f"{report['policy']}。净利差为负标记 CRITICAL，保本标记 WARNING，盈利标记 OK。",
             "金额单位为元，简单年化收益率以小数表示。按舍入前数值判定盈亏。", "",
             "|票据|面额|买入剩余天数|转售剩余天数|持有天数|买入价|转售价|总费用|净利差|简单年化收益率|状态|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["results"]:
        # ID 白名单排除了反引号，行内代码可原样保留下划线。
        cells = (f"`{value}`" if key == "id" else str(value) for key, value in row.items())
        lines.append("|" + "|".join(cells) + "|")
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
    parser.add_argument("--strict-exit", action="store_true", help="亏损时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(row["status"] == "CRITICAL" for row in report["results"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
