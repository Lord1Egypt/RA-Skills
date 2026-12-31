#!/usr/bin/env python3
"""认股权证无现金行权核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "认股权证无现金行权核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或行权授权。"
ZERO = D("0")
CENT = D("0.01")
SHARE = D("0.00000001")
REQUIRED = {"id", "units", "ratio", "strike", "reference_price", "share_cap"}


def plain(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def money(value):
    return format(cents(value), "f")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError(f"{key} 仅允许普通十进制，整数最多30位，小数最多12位")
    n = D(value)
    if n < ZERO or (not n and key in ("units", "ratio", "reference_price")):
        raise ValueError(f"{key} 超出允许范围")
    if key == "share_cap" and n != n.to_integral_value():
        raise ValueError("share_cap 必须为整股")
    if key == "declared_value" and n != n.quantize(CENT, rounding=ROUND_HALF_UP):
        raise ValueError("declared_value 必须为整分")
    return n if n else ZERO


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"exercises"}:
        raise ValueError("根对象仅允许 exercises")
    rows = data["exercises"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("exercises 必须为非空数组")
    results, alerts = [], []
    seen = set()
    with localcontext() as ctx:
        # 三因子乘积最多 126 位有效数字，整股与余数在除法展示前精确拆分。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"declared_value"}:
                raise ValueError("行权记录字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("id 格式无效")
            if key in seen:
                raise ValueError("id 重复")
            seen.add(key)
            nums = {k: number(v, k) for k, v in row.items() if k != "id"}
            p, strike = nums["reference_price"], nums["strike"]
            value = nums["units"] * nums["ratio"] * max(p - strike, ZERO)
            issued, cash = divmod(value, p)
            stock = issued * p
            settled = stock + cash
            declared = nums.get("declared_value")
            result = dict(id=key, units=plain(nums["units"]), ratio=plain(nums["ratio"]),
                          strike=plain(strike), reference_price=plain(p),
                          share_cap=plain(nums["share_cap"]),
                          declared_value=None if declared is None else money(declared),
                          net_shares=plain((value / p).quantize(SHARE, rounding=ROUND_HALF_UP)),
                          issued_shares=plain(issued),
                          fractional_shares=plain((cash / p).quantize(SHARE, rounding=ROUND_HALF_UP)),
                          fractional_cash=money(cash), stock_value=money(stock),
                          exercise_value=money(value), settlement_value=money(settled),
                          rounding_delta=money(cents(value) - cents(stock) - cents(cash)))
            results.append(result)
            if p <= strike:
                alerts.append(dict(id=key, level="WARNING", code="NO_INTRINSIC_VALUE",
                                   message="参考价不高于行权价，净股数为零。"))
            if issued > nums["share_cap"]:
                alerts.append(dict(id=key, level="CRITICAL", code="CAP_EXCEEDED",
                                   message="拟发行整股超过该笔上限。"))
            if value != settled or (declared is not None and declared != cents(value)):
                alerts.append(dict(id=key, level="CRITICAL", code="VALUE_CONFLICT",
                                   message="行权价值与结算合计或申报金额不符。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"逐笔股数上限为{POLICY}。金额单位为元。",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append("- **{level}** `{id}` {code}　{message}".format(**alert))
    if not report["alerts"]:
        lines.append("无预警。")
    for r in report["results"]:
        lines.extend(["", f"## 行权记录 `{r['id']}`", "",
                      "权证 {units} 份，转换比例 {ratio} 股/份，行权价 {strike}，参考价 {reference_price}。".format(**r),
                      "", "|净股数|拟发行整股|股数上限|零股|零股折现|",
                      "|---:|---:|---:|---:|---:|",
                      "|{net_shares}|{issued_shares}|{share_cap}|{fractional_shares}|{fractional_cash}|".format(**r),
                      "", "行权价值 {exercise_value}，整股市值 {stock_value}，结算合计 {settlement_value}，"
                      "分项舍入尾差 {rounding_delta}。".format(**r),
                      "", f"申报金额 {r['declared_value'] or '未提供'}。"])
    return "\n".join(lines)


def build_demo_data():
    base = dict(units="100", ratio="1.5", strike="8", reference_price="12", share_cap="50")
    return dict(exercises=[dict(base, id="A"), dict(base, id="B", strike="12"),
                           dict(base, id="C", units="103", declared_value="618.00")])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or token in ("Infinity", "-Infinity", "NaN"):
        raise ValueError("禁止科学计数法和非有限数")
    return number(token, "JSON")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
            parse_float=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
