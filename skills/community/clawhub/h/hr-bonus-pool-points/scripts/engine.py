#!/usr/bin/env python3
"""奖金积分封顶再分配核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "奖金积分封顶再分配核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或发放授权。"
ZERO, ONE, HUNDRED, CENT = D("0"), D("1"), D("100"), D("0.01")


def token(raw):
    if "e" in raw or "E" in raw or len(raw) > 128:
        raise ValueError("数值过长或使用科学记数法")
    return D(raw)


def reject_constant(raw):
    raise ValueError("不支持非有限数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str):
        if len(value) > 128 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
            raise ValueError(f"{key} 数值格式错误")
    n = D(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须为非负有限数")
    return n if n else ZERO


def cents(value, key):
    amount = number(value, key) * HUNDRED
    whole = amount.to_integral_value(rounding=ROUND_HALF_UP)
    if amount != whole:
        raise ValueError(f"{key} 必须为整分")
    return whole


def money(amount):
    return format((amount / HUNDRED).quantize(CENT, rounding=ROUND_HALF_UP), "f")


def allocate(pool, points, caps):
    awards = dict.fromkeys(points, ZERO)
    active = [i for i in points if points[i] and caps[i]]
    remaining = pool
    while active and remaining:
        total = sum((points[i] for i in active), ZERO)
        # 先交叉相乘判定封顶，避免循环小数影响临界比较。
        bound = {i for i in active if remaining * points[i] >= caps[i] * total}
        if bound:
            for i in bound:
                awards[i] = caps[i]
                remaining -= caps[i]
            active = [i for i in active if i not in bound]
            continue

        # 同一轮分母相同，直接按余数排序。未封顶者至少还有一分空间。
        residues = {}
        for i in active:
            awards[i], residues[i] = divmod(remaining * points[i], total)
        remaining -= sum((awards[i] for i in active), ZERO)
        for i in sorted(active, key=lambda i: (-residues[i], i)):
            if not remaining:
                break
            awards[i] += ONE
            remaining -= ONE
        break
    return awards, remaining


def calculate(data):
    if not isinstance(data, dict) or not (
        {"pool", "employees"} <= data.keys() <= {"pool", "employees", "require_full_allocation"}
    ):
        raise ValueError("须提供 pool 和 employees，仅可增设 require_full_allocation")
    full = data.get("require_full_allocation", False)
    rows = data["employees"]
    if not isinstance(full, bool) or not isinstance(rows, list) or not rows:
        raise ValueError("全额分配标记须为布尔值，员工须为非空数组")
    with localcontext() as ctx:
        # 每个输入最多 128 字符，覆盖积分对齐、求和及整分交叉乘积。
        ctx.prec = 450
        ctx.rounding = ROUND_HALF_UP
        pool = cents(data["pool"], "pool")
        points, caps = {}, {}
        for row in rows:
            if not isinstance(row, dict) or row.keys() != {"id", "points", "cap"}:
                raise ValueError("员工字段须为 id、points、cap")
            i = row["id"]
            if not isinstance(i, str) or not i or not i.isprintable() or i != i.strip():
                raise ValueError("员工 ID 须为无首尾空格的可打印字符串")
            if i in points:
                raise ValueError("员工 ID 重复")
            points[i] = number(row["points"], "points")
            caps[i] = cents(row["cap"], "cap")

        awards, left = allocate(pool, points, caps)
        results = [dict(id=i, points=format(points[i].normalize(), "f"),
                        cap=money(caps[i]), award=money(awards[i])) for i in sorted(points)]
        alerts = []
        if left:
            alerts.append(dict(level="CRITICAL" if full else "WARNING", code="UNSPENT_POOL",
                               message="正积分员工可用额度不足，无法全额分配。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, require_full_allocation=full,
                    pool=money(pool), allocated=money(pool - left), unspent=money(left),
                    employees=results, alerts=alerts)


def render_markdown(report):
    required = "是" if report["require_full_allocation"] else "否"
    lines = [f"# {TITLE}", "", NOTICE, "", f"个人上限及全额分配规则为{POLICY}。要求全额分配：{required}。",
             "", f"奖金池 {report['pool']} 元，已分配 {report['allocated']} 元，结余 {report['unspent']} 元。",
             "", "## 分配明细", "", "|员工 ID|积分|上限（元）|奖金（元）|", "|---|---:|---:|---:|"]
    for row in report["employees"]:
        label = re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", row["id"])
        lines.append(f"|{label}|{row['points']}|{row['cap']}|{row['award']}|")
    lines.extend(["", "## 风险提示", ""])
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    return dict(pool="6000.01", require_full_allocation=True, employees=[
        dict(id="E01", points=60, cap=2400), dict(id="E02", points=30, cap=2500),
        dict(id="E03", points=10, cap=1100), dict(id="E04", points=0, cap=500)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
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
