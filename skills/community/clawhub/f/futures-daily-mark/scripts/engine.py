"""期货逐日盯市损益复核。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "期货逐日盯市损益复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助复核，不构成最终审计结论或交易建议。"
ZERO = D("0")
CENT = D("0.01")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, 'f') if isinstance(value, D) else str(value)
    if not re.fullmatch(r"[+-]?[0-9]{1,40}(?:\.[0-9]{1,20})?", token):
        raise ValueError(f"{key} 格式无效或超出位数限制")
    n = D(value)
    return n if n else ZERO


def json_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    number(token, "JSON 数字")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=json_number, parse_int=json_number,
                      parse_constant=json_number, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def contracts(value, key):
    n = number(value, key)
    if n != n.to_integral_value() or (key == "contracts" and not n):
        raise ValueError(f"{key} 必须为整数手，成交手数不能为零")
    return n.to_integral_value()


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def cash(value, key):
    n = number(value, key)
    if n != n.quantize(CENT, rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须为整分")
    return n


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    with localcontext() as ctx:
        # 三因子各最多 60 位，另留价差、跨日累加及分位量化空间。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "opening_contracts prior_mark multiplier days", "tolerance")
    position = contracts(data["opening_contracts"], "opening_contracts")
    prior = number(data["prior_mark"], "prior_mark")
    multiplier = number(data["multiplier"], "multiplier")
    tolerance = cash(data.get("tolerance", "0.00"), "tolerance")
    if multiplier <= ZERO or tolerance < ZERO:
        raise ValueError("乘数须为正，容差不得为负")
    if not isinstance(data["days"], list) or not data["days"]:
        raise ValueError("days 必须为非空数组")

    rows = []
    seen = set()
    previous = None
    overall = "OK"
    for day in data["days"]:
        fields(day, "date settlement_mark fills posted_cash")
        stamp = day["date"]
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
            raise ValueError("日期格式须为 YYYY-MM-DD")
        current = date.fromisoformat(stamp)
        if previous is not None and current <= previous:
            raise ValueError("日期必须严格递增")
        previous = current
        mark = number(day["settlement_mark"], "settlement_mark")
        posted = cash(day["posted_cash"], "posted_cash")
        if not isinstance(day["fills"], list):
            raise ValueError("fills 必须为数组")
        opening = position
        carry = opening * (mark - prior) * multiplier
        trades = ZERO
        details = []
        for fill in day["fills"]:
            fields(fill, "id contracts price")
            fid = fill["id"]
            if not isinstance(fid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", fid):
                raise ValueError("成交 ID 格式无效")
            if fid in seen:
                raise ValueError("成交 ID 重复")
            seen.add(fid)
            qty = contracts(fill["contracts"], "contracts")
            price = number(fill["price"], "price")
            pnl = qty * (mark - price) * multiplier
            trades += pnl
            position += qty
            details.append(dict(id=fid, contracts=plain(qty), price=plain(price), pnl=money(pnl)))

        variation = (carry + trades).quantize(CENT, rounding=ROUND_HALF_UP)
        difference = posted - variation
        if abs(difference) > tolerance:
            status = overall = "CRITICAL"
        elif difference:
            status = "WARN"
            if overall == "OK":
                overall = status
        else:
            status = "OK"
        rows.append(dict(date=stamp, opening_contracts=plain(opening), prior_mark=plain(prior),
                         settlement_mark=plain(mark), opening_pnl=money(carry), fills=details,
                         fills_pnl=money(trades), closing_contracts=plain(position),
                         variation=money(variation), posted_cash=money(posted),
                         difference=money(difference), status=status))
        prior = mark
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, multiplier=plain(multiplier),
                tolerance=money(tolerance), status=overall, days=rows)


def build_demo_data():
    return dict(opening_contracts=2, prior_mark=100, multiplier=10, tolerance="0.02",
                days=[
                    dict(date="2026-03-02", settlement_mark=102, posted_cash=50,
                         fills=[dict(id="F1", contracts=-1, price=103)]),
                    dict(date="2026-03-03", settlement_mark=101, posted_cash="-9.99", fills=[]),
                    dict(date="2026-03-04", settlement_mark=103, posted_cash=39,
                         fills=[dict(id="F2", contracts=2, price=102)]),
                ])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"总体 **{report['status']}**，乘数 {report['multiplier']}，"
             f"现金容差 {report['tolerance']}（{POLICY}）。",
             "差额为实入账减应入账。每日合计按未舍入损益计算。"]
    for row in report["days"]:
        lines.extend(["", f"## {row['date']} · {row['status']}", "",
                      f"净手数 {row['opening_contracts']} → {row['closing_contracts']}，"
                      f"结算价 {row['prior_mark']} → {row['settlement_mark']}。",
                      f"期初仓损益 {row['opening_pnl']}，成交损益 {row['fills_pnl']}。",
                      f"应入账 {row['variation']}，实入账 {row['posted_cash']}，"
                      f"差额 **{row['difference']}**。"])
        if row["fills"]:
            lines.extend(["", "|成交 ID|手数|成交价|损益|", "|---|---:|---:|---:|"])
            for f in row["fills"]:
                lines.append(f"|`{f['id']}`|{f['contracts']}|{f['price']}|{f['pnl']}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重差异返回 2")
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
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
