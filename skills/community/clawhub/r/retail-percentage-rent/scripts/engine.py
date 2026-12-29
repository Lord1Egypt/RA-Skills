#!/usr/bin/env python3
"""商铺营业额提成租金与起算点。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商铺营业额提成租金与起算点"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或结算依据。"
ZERO = D("0")
CENT = D("0.01")
REQUIRED = {"annual_base", "rate", "sales", "returns", "exclusions", "advances"}


def decimal_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数最多 30 位，小数最多 12 位")
    return D(token)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        n = value
    else:
        n = decimal_token(str(value))
    places = 12 if field == "rate" else 2
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 30
            or n.as_tuple().exponent < -places):
        raise ValueError(f"{field} 须为非负数，整数最多 30 位，小数最多 {places} 位")
    if field == "rate" and not ZERO < n <= D("1"):
        raise ValueError("rate 须在 (0, 1] 内")
    return n or ZERO


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return result


def parse_input(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token)


def aggregate(rows, field):
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError(f"{field} 须为最多 10000 条明细的数组")
    ids = set()
    total = ZERO
    for index, row in enumerate(rows):
        label = f"{field}[{index}]"
        if not isinstance(row, dict) or set(row) != {"id", "amount"}:
            raise ValueError(f"{label} 仅需 id 和 amount")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", key):
            raise ValueError(f"{label} 的 id 无效")
        if key in ids:
            raise ValueError(f"{label} 的 id 重复")
        ids.add(key)
        amount = number(row["amount"], f"{label}.amount")
        if not amount:
            raise ValueError(f"{label} 金额须为正")
        total += amount
    return total, ids


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    if not isinstance(data, dict) or not REQUIRED <= data.keys() <= REQUIRED | {"declared_rent"}:
        raise ValueError("须提供 annual_base、rate、sales、returns、exclusions、advances，仅可增填 declared_rent")
    # 30 位整数、12 位费率精度及最多 10000 笔汇总，另留除法保护位。
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        base = number(data["annual_base"], "annual_base")
        rate = number(data["rate"], "rate")
        sales = number(data["sales"], "sales")
        returns, returned = aggregate(data["returns"], "returns")
        exclusions, excluded = aggregate(data["exclusions"], "exclusions")
        advances, _ = aggregate(data["advances"], "advances")
        if returned & excluded:
            raise ValueError("退货与排除项的销售明细 id 重叠，拒绝重复扣减")
        net = sales - returns - exclusions
        if net < ZERO:
            raise ValueError("退货与排除合计超过销售额")

        # 等价于 rate * max(net - base / rate, 0)，避免用已舍入起算点计租。
        extra = max(net * rate - base, ZERO).quantize(CENT, rounding=ROUND_HALF_UP)
        total = base + extra
        difference = total - advances
        declared = None
        alerts = []
        if "declared_rent" in data:
            declared = number(data["declared_rent"], "declared_rent")
            if declared != total:
                alerts.append(dict(level="CRITICAL", code="RENT_CONFLICT",
                                   message="申报年租金与测算年租金不一致，请核对。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    annual_base=money(base), rate=format(rate.normalize(), "f"),
                    sales=money(sales), returns_total=money(returns),
                    exclusions_total=money(exclusions), net_sales=money(net),
                    breakpoint=money(base / rate), percentage_rent=money(extra),
                    total_rent=money(total), advances_total=money(advances),
                    balance=money(max(ZERO, difference)), refund=money(max(ZERO, -difference)),
                    declared_rent=None if declared is None else money(declared), alerts=alerts)


def demo():
    return dict(annual_base="120000", rate="0.06", sales="2500000",
                returns=[dict(id="R1", amount="40000")],
                exclusions=[dict(id="X1", amount="60000")],
                advances=[dict(id="A1", amount="60000"), dict(id="A2", amount="60000")],
                declared_rent="145000")


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"年保底、提成率与起算点均为{POLICY}。",
             "", f"提成率（小数）为 {report['rate']}。起算点仅展示到分，计租前不舍入。",
             "", "## 年度结算", "", "|项目|金额（元）|", "|---|---:|"]
    for key, label in (("annual_base", "年保底"), ("sales", "销售额"),
                       ("returns_total", "退货合计"), ("exclusions_total", "排除合计"),
                       ("net_sales", "净销售额"), ("breakpoint", "自然起算点"),
                       ("percentage_rent", "提成租金"), ("total_rent", "测算年租金"),
                       ("advances_total", "预付合计"), ("balance", "应补"),
                       ("refund", "应退"), ("declared_rent", "申报年租金")):
        value = report[key] if report[key] is not None else "未提供"
        lines.append(f"|{label}|{value}|")
    lines.extend(["", "## 核对提示", ""])
    if not report["alerts"]:
        lines.append("无冲突提示。")
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} {alert['message']}")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="申报金额冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_input(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
