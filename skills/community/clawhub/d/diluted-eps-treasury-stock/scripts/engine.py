#!/usr/bin/env python3
"""库存股法稀释每股收益复算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "库存股法稀释每股收益复算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复算，不构成最终审计意见。"
ZERO = D("0")
UNIT = D("0.000001")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,18})?", token):
        raise ValueError("须用普通十进制数，整数部分最多 40 位，小数部分最多 18 位")
    value = D(token)
    return value if value else ZERO


def number(obj, key, *, integral=False, allow_zero=False):
    raw = obj[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, str, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(raw, D):
        if not raw.is_finite() or not -18 <= raw.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数值无效")
        raw = format(raw, "f")
    value = parse_number(str(raw))
    if value < ZERO or (not allow_zero and not value):
        raise ValueError(key + (" 不能为负" if allow_zero else " 必须为正"))
    if integral and value != value.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    return value


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_number,
                      parse_float=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def plain(value):
    if not value:
        return "0"
    token = format(value, "f")
    return token.rstrip("0").rstrip(".") if "." in token else token


def rounded(value):
    return plain(value.quantize(UNIT, rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        # Keep products and sums exact, with guard digits for the final ratios.
        ctx.prec = 400
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "common_profit basic_weighted_shares average_price period_days lots",
           "reported_diluted_eps")
    profit = number(data, "common_profit")
    basic = number(data, "basic_weighted_shares")
    price = number(data, "average_price")
    period = number(data, "period_days", integral=True)
    if not isinstance(data["lots"], list):
        raise ValueError("lots 须为数组")

    seen = set()
    rows = []
    total = ZERO
    divisor = price * period
    for lot in data["lots"]:
        fields(lot, "id count strike active_days")
        ident = lot["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[\w.-]+", ident):
            raise ValueError("id 仅允许字母、数字、下划线、点和短横线")
        if ident in seen:
            raise ValueError("批次 id 重复")
        seen.add(ident)
        count = number(lot, "count", integral=True)
        strike = number(lot, "strike", allow_zero=True)
        days = number(lot, "active_days", integral=True, allow_zero=True)
        if days > period:
            raise ValueError("active_days 超出 period_days")

        included = strike < price
        proceeds = count * strike if included else ZERO
        # Common denominator P * period avoids rounding each lot before addition.
        numerator = (count * price - proceeds) * days if included else ZERO
        total += numerator
        rows.append(dict(id=ident, count=plain(count), strike=plain(strike),
                         active_days=plain(days), included=included, proceeds=plain(proceeds),
                         weighted_increment=rounded(numerator / divisor)))

    diluted = basic * divisor + total
    eps = rounded(profit * divisor / diluted)
    reported = None
    alerts = []
    if "reported_diluted_eps" in data:
        reported = plain(number(data, "reported_diluted_eps", allow_zero=True))
        if rounded(D(reported)) != eps:
            alerts.append(dict(level="CRITICAL", code="EPS_CONFLICT",
                               message="已报稀释每股收益与复算值按六位小数比较不一致。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, common_profit=plain(profit),
                basic_weighted_shares=plain(basic), average_price=plain(price),
                period_days=plain(period), lots=rows, weighted_increment=rounded(total / divisor),
                diluted_weighted_shares=rounded(diluted / divisor), basic_eps=rounded(profit / basic),
                diluted_eps=eps, reported_diluted_eps=reported, alerts=alerts)


def demo():
    return dict(common_profit=1200000, basic_weighted_shares=1000000, average_price=20,
                period_days=360, reported_diluted_eps="1.2",
                lots=[dict(id="A", count=200000, strike=10, active_days=180),
                      dict(id="B", count=80000, strike=20, active_days=360),
                      dict(id="C", count=50000, strike=25, active_days=90)])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], f"六位小数核对口径为{POLICY}。", "",
             f"普通股利润 {r['common_profit']} 元，基本加权股数 {r['basic_weighted_shares']} 股，"
             f"均价 {r['average_price']} 元/股，期间 {r['period_days']} 天。", "",
             "## 批次明细", "", "|批次|数量|行权价|有效天数|处理|行权款|加权增股|",
             "|---|---:|---:|---:|---|---:|---:|"]
    for lot in r["lots"]:
        status = "计入" if lot["included"] else "排除（行权价≥均价）"
        lines.append(f"|`{lot['id']}`|{lot['count']}|{lot['strike']}|{lot['active_days']}|"
                     f"{status}|{lot['proceeds']}|{lot['weighted_increment']}|")
    lines += ["", "## 复算结果", "",
              f"加权增股 {r['weighted_increment']} 股，稀释加权股数 {r['diluted_weighted_shares']} 股。",
              f"基本每股收益 {r['basic_eps']} 元/股，稀释每股收益 **{r['diluted_eps']}** 元/股。", ""]
    if r["reported_diluted_eps"] is None:
        lines.append("未提供已报值，未核对。")
    else:
        lines.append(f"已报稀释每股收益 {r['reported_diluted_eps']} 元/股。")
        if not r["alerts"]:
            lines.append("核对一致。")
    for alert in r["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} {alert['message']}")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="已报值冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load_data(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
