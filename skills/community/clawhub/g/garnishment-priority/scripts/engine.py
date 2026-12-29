#!/usr/bin/env python3
"""薪资扣押顺位与保留额复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "薪资扣押顺位与保留额复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助复核，不构成最终审计结论或扣款指令。"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    if len(token) > 128 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("须使用普通十进制数，长度不超过 128")
    return Decimal(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(source):
    return json.loads(source, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 须为十进制数")
    n = parse_number(value) if isinstance(value, str) else Decimal(value)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 128 or n.as_tuple().exponent < -128:
        raise ValueError(f"{key} 须为范围内的非负数")
    return n or ZERO


def money(obj, key):
    n = number(obj[key], key)
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    if rounded != n:
        raise ValueError(f"{key} 须精确到分")
    return rounded


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def read_claims(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("claims 须为非空数组")
    ids, priorities = set(), set()
    claims = []
    for row in rows:
        fields(row, "id priority balance period_limit")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.\u4e00-\u9fff-]{1,64}", key):
            raise ValueError("id 须为 1 至 64 个中英文字符、数字、点、下划线或连字符")
        if key in ids:
            raise ValueError("id 重复")
        ids.add(key)
        p = number(row["priority"], "priority")
        if not p or p != p.to_integral_value():
            raise ValueError("priority 须为正整数")
        if p in priorities:
            raise ValueError("priority 不得并列")
        priorities.add(p)
        claims.append(dict(id=key, priority=int(p), balance=money(row, "balance"),
                           period_limit=money(row, "period_limit")))
    return sorted(claims, key=lambda row: row["priority"])


def calculate(data):
    # 每个输入数最多 128 字符，乘法保留全部有效位后才对可扣额取分。
    with localcontext() as ctx:
        ctx.prec = 300
        ctx.rounding = ROUND_HALF_UP
        fields(data, "D F r claims", "proposed_deduction")
        pay, floor = money(data, "D"), money(data, "F")
        rate = number(data["r"], "r")
        if rate > Decimal("1"):
            raise ValueError("r 须在 [0,1] 内")
        claims = read_claims(data["claims"])
        proposed = money(data, "proposed_deduction") if "proposed_deduction" in data else None
        pool = max(ZERO, min(pay - floor, pay * rate)).quantize(CENT, rounding=ROUND_HALF_UP)
        remaining = pool
        for row in claims:
            paid = min(row["balance"], row["period_limit"], remaining)
            remaining -= paid
            row.update(deduction=paid, outstanding=row["balance"] - paid, remaining_pool=remaining)
        total = pool - remaining
        alerts = []
        if proposed is not None and proposed != total:
            alerts.append(dict(level="CRITICAL", code="DEDUCTION_CONFLICT",
                               message=f"拟扣总额 {proposed} 元与顺位核算总额 {total} 元不符。"))
        if pay < floor:
            alerts.append(dict(level="WARNING", code="BELOW_FLOOR",
                               message="扣前可支配薪资已低于保留额，本期可扣额为零。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, D=pay, F=floor,
                    r=format(rate.normalize(), "f"), proposed_deduction=proposed,
                    attachable_pay=pool, total_deduction=total, remaining_pool=remaining,
                    take_home_pay=pay - total, claims=claims, alerts=alerts)


def build_demo_data():
    return dict(D=6000, F=4200, r="0.25", proposed_deduction=1700, claims=[
        dict(id="B", priority=2, balance=3000, period_limit=900),
        dict(id="A", priority=1, balance=800, period_limit=1000),
    ])


def render_markdown(report):
    r = report
    lines = [f"# {r['title']}", "", f"保留额、比例上限、顺位及各期限额均为{r['policy']}。",
             r["disclaimer"], "", "## 本期核算（元）", "",
             f"可支配薪资 {r['D']}，保留额 {r['F']}，比例上限 {r['r']}。",
             f"可扣额 {r['attachable_pay']}，合计扣款 {r['total_deduction']}，"
             f"未用额度 {r['remaining_pool']}，到手薪资 **{r['take_home_pay']}**。"]
    if r["proposed_deduction"] is not None:
        lines.append(f"拟扣总额 {r['proposed_deduction']}。")
    lines += ["", "## 顺位明细（元）", "",
              "|编号|顺位|期初余额|本期限额|扣款|未清余额|扣后剩余额度|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for row in r["claims"]:
        lines.append("|`{id}`|{priority}|{balance}|{period_limit}|{deduction}|"
                     "{outstanding}|{remaining_pool}|".format(**row))
    lines += ["", "## 复核提示", ""]
    lines.extend("- **{level}** {code}　{message}".format(**a) for a in r["alerts"])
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
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
