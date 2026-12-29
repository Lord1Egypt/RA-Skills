#!/usr/bin/env python3
"""股东表决出席比例与通过门槛。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "股东表决出席比例与通过门槛"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或法律意见。"
MODES = {"present": "全部出席", "votes_cast": "赞成与反对合计"}
ZERO = D("0")


class NumericToken(str):
    """保留数字原文，同时与 JSON 字符串区分。"""


def plain_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return NumericToken(token)


def reject_constant(token):
    raise ValueError("禁止非有限数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=plain_token, parse_int=plain_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError(f"{key} 须为十进制数")
    token = str(value)
    if len(token) > 128 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", token):
        raise ValueError(f"{key} 格式无效或超过 128 字符")
    n = D(token)
    if key in ("q", "r"):
        if not ZERO <= n <= D("1"):
            raise ValueError(f"{key} 须在 [0,1] 内")
    elif n < ZERO or n != n.to_integral_value():
        raise ValueError(f"{key} 须为非负整数")
    return n.normalize() if n else ZERO


def fixed(n):
    return format(n.normalize(), "f") if n else "0"


def percent(part, base):
    result = (part * D("100") / base).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(result, "f")


def minimum_units(product):
    # 非负门槛须取满足不等式的最小整数，不能按显示百分比倒推。
    whole, remainder = divmod(product, D("1"))
    return whole + (D("1") if remainder else ZERO)


def check_id(value):
    if type(value) is not str or not value or len(value) > 64 or value != value.strip():
        raise ValueError("id 须为 1 至 64 字符且首尾无空白")
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
           or 0xd800 <= ord(c) <= 0xdfff for c in value):
        raise ValueError("id 含控制字符或无效字符")
    return value


def evaluate(row):
    if not isinstance(row, dict) or set(row) != set("id E P Y N A q r base_mode".split()):
        raise ValueError("每项须且仅含 id E P Y N A q r base_mode")
    identifier = check_id(row["id"])
    mode = row["base_mode"]
    if mode not in tuple(MODES):
        raise ValueError("base_mode 限 present 或 votes_cast")
    values = {k: number(row[k], k) for k in "EPYNAqr"}
    eligible, present, yes, no, abstain, q, r = values.values()
    base = present if mode == "present" else yes + no
    if not ZERO < present <= eligible or not base:
        raise ValueError("须满足 0 < P ≤ E 且表决基数大于零")

    total = yes + no + abstain
    alerts = []
    result = dict(id=identifier, base_mode=mode, **{k: fixed(v) for k, v in values.items()},
                  total=fixed(total), B=fixed(base), attendance_pct=None, approval_pct=None,
                  min_present=None, min_yes=None, quorum_met=None, approval_met=None,
                  passed=False, min_switches=None, alerts=alerts)

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    if total != present:
        critical("TALLY_CONFLICT", "出席数与赞成、反对及弃权合计不符，暂停测算。")
        return result

    quorum_target = q * eligible
    approval_target = r * base
    quorum = present >= quorum_target
    approved = yes >= approval_target
    required = minimum_units(approval_target)
    switches = max(ZERO, required - yes)
    result.update(attendance_pct=percent(present, eligible), approval_pct=percent(yes, base),
                  min_present=fixed(minimum_units(quorum_target)), min_yes=fixed(required),
                  quorum_met=quorum, approval_met=approved, passed=quorum and approved)
    if not quorum:
        critical("QUORUM_SHORT", "出席不足，改投无法增加出席数。")
    if not approved:
        critical("APPROVAL_SHORT", "赞成数未达到门槛。")
    if switches > no:
        critical("INSUFFICIENT_NO", "全部反对票改投仍无法达到赞成门槛。")
    elif quorum:
        result["min_switches"] = fixed(switches)
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"motions"}:
        raise ValueError("顶层须且仅含 motions")
    rows = data["motions"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("motions 须为非空数组")
    with localcontext() as ctx:
        # 两个最多 128 字符的因子相乘仍精确，比例显示另留保护位。
        ctx.prec = 270
        ctx.rounding = ROUND_HALF_UP
        results = []
        seen = set()
        for index, row in enumerate(rows):
            try:
                result = evaluate(row)
                if result["id"] in seen:
                    raise ValueError("id 重复")
                seen.add(result["id"])
                results.append(result)
            except ValueError as exc:
                raise ValueError(f"motions[{index}] {exc}") from exc
    return dict(policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    common = dict(E=100, P=60, Y=25, N=25, A=10, q="0.6", r="0.5")
    return {"motions": [dict(common, id="议案甲", base_mode="votes_cast"),
                        dict(common, id="议案乙", base_mode="present"),
                        dict(common, id="议案丙", base_mode="present", q="0.7")]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"门槛与基数口径均为{POLICY}。{NOTICE}"]
    for row in report["results"]:
        label = re.sub(r"([!-/:-@\[-\x60{-~])", r"\\\1", row["id"])
        lines += ["", f"## {label}", "",
                  f"可表决 {row['E']}，出席 {row['P']}，赞成 {row['Y']}，反对 {row['N']}，"
                  f"弃权 {row['A']}，合计 {row['total']}。",
                  f"基数取{MODES[row['base_mode']]}（{row['B']}），"
                  f"出席门槛 q = {row['q']}，赞成门槛 r = {row['r']}。", ""]
        if row["quorum_met"] is not None:
            lines += ["|指标|实际比例|最低单位数|结果|", "|---|---:|---:|---|"]
            for title, pct, minimum, met in (("出席", "attendance_pct", "min_present", "quorum_met"),
                                              ("赞成", "approval_pct", "min_yes", "approval_met")):
                status = "达标" if row[met] else "未达标"
                lines.append(f"|{title}|{row[pct]}%|{row[minimum]}|{status}|")
            switches = row["min_switches"]
            action = "仅靠改投不可行" if switches is None else f"最少需 {switches} 个反对单位改投赞成"
            lines += ["", f"**{'通过' if row['passed'] else '未通过'}**。{action}。"]
        for alert in row["alerts"]:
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
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(row["alerts"] for row in report["results"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
