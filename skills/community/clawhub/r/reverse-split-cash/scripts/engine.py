#!/usr/bin/env python3
"""并股零股现金替代核验。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "并股零股现金替代核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计结论或税务意见。"
CENT = D("0.01")
ZERO = D("0")


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def identifier(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value)):
        raise ValueError("标识须为非空字符串，禁止首尾空白、控制字符或换行")
    return value


def number(value, key, *, count=False, cents=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 格式或位数无效")
    n = D(token)
    if n < ZERO or (count and (not n or n != n.to_integral_value())):
        raise ValueError(f"{key} 须为正整数" if count else f"{key} 不得为负")
    if cents and n != n.quantize(CENT, rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 须精确到分")
    return n.copy_abs() if n else ZERO


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def fraction(r, d):
    a, b = r, d
    while b:
        a, b = b, a % b
    return f"{plain(r / a)}/{plain(d / a)}"


def calculate(data):
    # 30 integer digits per input, 12 decimal places. Even with 20 extra
    # digits for pooling, the common denominator is below 10**110.
    with localcontext() as ctx:
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        fields(data, "old_shares new_shares cash_price lots", ("reported_cash",))
        old = number(data["old_shares"], "old_shares", count=True)
        new = number(data["new_shares"], "new_shares", count=True)
        price = number(data["cash_price"], "cash_price")
        if old <= new or not price:
            raise ValueError("并股要求旧股数大于新股数，现金单价须为正")
        if not isinstance(data["lots"], list) or not data["lots"]:
            raise ValueError("lots 须为非空数组")
        seen, pools = set(), {}
        for lot in data["lots"]:
            fields(lot, "owner_id lot_id shares basis")
            owner = identifier(lot["owner_id"])
            lot_id = identifier(lot["lot_id"])
            if lot_id in seen:
                raise ValueError("lot_id 重复")
            seen.add(lot_id)
            shares, basis = pools.get(owner, (ZERO, ZERO))
            pools[owner] = (shares + number(lot["shares"], "shares", count=True),
                            basis + number(lot["basis"], "basis"))

        actual = data.get("reported_cash", {})
        if not isinstance(actual, dict):
            raise ValueError("reported_cash 须为对象")
        for key in actual:
            if identifier(key) not in pools:
                raise ValueError("实报现金对应的持有人不存在")

        rows, alerts = [], []
        for owner, (shares, basis) in sorted(pools.items()):
            units = shares * new
            whole, remainder = divmod(units, old)
            # Keep a common denominator until the final gain calculation.
            proceeds = price * remainder / old
            part = basis * remainder / units
            retained = basis * (units - remainder) / units
            gain = remainder * (price * units - basis * old) / (old * units)
            cash = money(proceeds)
            reported = money(number(actual[owner], "reported_cash", cents=True)) if owner in actual else None
            if reported is not None and reported != cash:
                alerts.append(dict(owner_id=owner, level="CRITICAL", code="CASH_CONFLICT",
                                   message="实报现金与应付现金不符"))
            if gain < ZERO:
                alerts.append(dict(owner_id=owner, level="WARNING", code="CASH_LOSS",
                                   message="舍入前零股损益为负"))
            rows.append(dict(owner_id=owner, shares=plain(shares), pooled_basis=money(basis),
                             whole_shares=plain(whole), fraction=fraction(remainder, old),
                             whole_basis=money(retained), fractional_basis=money(part),
                             cash=cash, cash_gain=money(gain), reported_cash=reported))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, old_shares=plain(old),
                    new_shares=plain(new), cash_price=plain(price), owners=rows, alerts=alerts)


def demo():
    return dict(old_shares=5, new_shares=1, cash_price="10",
                lots=[dict(owner_id="A", lot_id="L1", shares=3, basis=3),
                      dict(owner_id="A", lot_id="L2", shares=2, basis=4),
                      dict(owner_id="B", lot_id="L3", shares=7, basis=21)],
                reported_cash={"A": 0, "B": "3.99"})


def escape(value):
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", value)


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"核验规则为{POLICY}。",
             f"每 {report['old_shares']} 股并为 {report['new_shares']} 股，每新股现金单价 {report['cash_price']}。",
             "", "## 持有人明细", "",
             "|持有人|旧股|合并成本|整股|零股|整股成本|零股成本|应付现金|零股损益|实报现金|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["owners"]:
        values = [escape(row["owner_id"]), *list(row.values())[1:]]
        lines.append("|" + "|".join(v if v is not None else "未提供" for v in values) + "|")
    lines += ["", "## 核验提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} {escape(alert['owner_id'])}　{alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限值")
    return number(token, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_float=parse_number, parse_int=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
