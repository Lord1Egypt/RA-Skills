#!/usr/bin/env python3
"""预防更换年龄成本率优化。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "预防更换年龄成本率优化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或设备更换指令。"
ZERO, ONE = D("0"), D("1")


def number(value, key="数字"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{key} 仅允许普通十进制，整数最多36位，小数最多18位")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n if n else ZERO


def raw_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=raw_decimal,
                      parse_int=raw_decimal, parse_constant=raw_decimal,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def ordered(rows, key):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 须为非空数组")
    previous = ZERO
    seen = set()
    for row in rows:
        fields(row, "age mass" if key == "life" else "id age")
        age = number(row["age"], "age")
        if age <= previous:
            raise ValueError(f"{key} 年龄须为正且严格递增")
        previous = age
        if key == "life":
            yield age, share(row["mass"], "mass")
        else:
            label = row["id"]
            if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9一-龥_-]{1,64}", label):
                raise ValueError("候选 ID 无效")
            if label in seen:
                raise ValueError("候选 ID 重复")
            seen.add(label)
            yield age, label


def share(value, key):
    n = number(value, key)
    if n > ONE:
        raise ValueError(f"{key} 不得超过1")
    return n


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n, step):
    return plain(n.quantize(D(step), rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        # 输入最多36位整数和18位小数，期望值最多36位小数，交叉乘积最多144位。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return optimize(data)


def optimize(data):
    fields(data, "planned_cost failure_cost life cutoffs", "max_failure_share")
    planned = number(data["planned_cost"], "planned_cost")
    failure = number(data["failure_cost"], "failure_cost")
    limit = (share(data["max_failure_share"], "max_failure_share")
             if "max_failure_share" in data else None)
    life = list(ordered(data["life"], "life"))
    if sum((p for _, p in life), ZERO) != ONE:
        raise ValueError("寿命概率质量之和必须恰为1")

    rows = []
    index = 0
    failed = elapsed = ZERO
    best = None
    for cutoff, label in ordered(data["cutoffs"], "cutoffs"):
        while index < len(life) and life[index][0] <= cutoff:
            age, mass = life[index]
            failed += mass
            elapsed += age * mass
            index += 1
        surviving = ONE - failed
        duration = elapsed + surviving * cutoff
        if duration <= ZERO:
            raise ValueError("期望服役期须大于0")
        cost = failure * failed + planned * surviving
        row = dict(id=label, age=plain(cutoff), failure_share=plain(failed),
                   survival_share=plain(surviving), expected_cost=rounded(cost, "0.01"),
                   expected_service=plain(duration), cost_rate=rounded(cost / duration, "0.000001"))
        rows.append(row)
        if best is None or cost * best_duration < best_cost * duration:
            best = row
            best_cost, best_duration, best_share = cost, duration, failed

    alerts = []
    if limit is not None and best_share > limit:
        alerts.append(dict(level="CRITICAL", code="FAILURE_SHARE_EXCEEDED",
                           message="最低成本率方案的故障占比超过拟议上限，请复核。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                max_failure_share=plain(limit) if limit is not None else None,
                candidates=rows, best=best, alerts=alerts)


def demo():
    return dict(planned_cost=100, failure_cost=300, max_failure_share="0.15",
                life=[dict(age=6, mass="0.2"), dict(age=12, mass="0.3"),
                      dict(age=18, mass="0.5")],
                cutoffs=[dict(id="A", age=4), dict(id="B", age=10), dict(id="C", age=18)])


def render_markdown(report):
    b = report["best"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"故障占比上限（{POLICY}）为 {report['max_failure_share'] or '未设置'}。",
             "", "## 最低成本率方案", "",
             f"方案 {b['id']}，更换年龄 {b['age']}，成本率 {b['cost_rate']}，故障占比 {b['failure_share']}。",
             "", "## 候选方案", "", "到龄当刻故障计入故障更换。占比以 0 至 1 表示。", "",
             "|编号|年龄|故障占比|存活占比|期望成本|期望服役期|成本率|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(row.values()) + "|" for row in report["candidates"])
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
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
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
