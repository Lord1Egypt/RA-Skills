#!/usr/bin/env python3
"""信用等级迁徙敞口推演。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "信用等级迁徙敞口推演"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助推演，须人工复核，不构成最终审计结论。"
ZERO = D(0)
ONE = D(1)


def number(value, field, fraction=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", str(value)):
        raise ValueError(f"{field} 要求普通十进制，整数最多30位，小数最多18位")
    n = D(value)
    if n < ZERO or (fraction and n > ONE):
        raise ValueError(f"{field} 比例须在 [0,1]" if fraction else f"{field} 不得为负")
    return ZERO if n.is_zero() and n.is_signed() else n


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    number(token, "JSON 数值")
    # Preserve the lexical form even for tiny fixed-point fractions.
    return token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段或等级重复")
    return obj


def loads(source):
    return json.loads(source, object_pairs_hook=unique_object, parse_int=raw_number,
                      parse_float=raw_number, parse_constant=raw_number)


def check_grades(obj, expected, field):
    if not isinstance(obj, dict) or obj.keys() != expected:
        raise ValueError(f"{field} 等级缺失或多余，应包含 {', '.join(sorted(expected))}")


def validate(data):
    required = {"periods", "exposures", "transition", "recovery"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"loss_limit"}:
        raise ValueError("必填 periods、exposures、transition、recovery，仅可选 loss_limit")
    periods = number(data["periods"], "periods")
    if not ONE <= periods <= D(120) or periods != periods.to_integral_value():
        raise ValueError("periods 必须为 1 至 120 的整数")
    limit = number(data["loss_limit"], "loss_limit") if "loss_limit" in data else None
    balances = data["exposures"]
    if not isinstance(balances, dict) or not 1 <= len(balances) <= 50:
        raise ValueError("exposures 需要 1 至 50 个存续等级")
    for grade in balances:
        if (not isinstance(grade, str) or grade == "D" or
                not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_+-]{0,31}", grade)):
            raise ValueError("存续等级标识无效，D 为保留违约态")
    grades = sorted(balances)
    states = grades + ["D"]
    check_grades(data["recovery"], set(grades), "recovery")
    check_grades(data["transition"], set(states), "transition")
    opening = {g: number(balances[g], f"exposures.{g}") for g in grades}
    rates = {g: number(data["recovery"][g], f"recovery.{g}", True) for g in grades}
    matrix = {}
    for g in states:
        row = data["transition"][g]
        check_grades(row, set(states), f"transition.{g}")
        matrix[g] = {j: number(row[j], f"transition.{g}.{j}", True) for j in states}
    return int(periods), limit, opening, rates, matrix


def money(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    count, limit, balances, rates, matrix = validate(data)
    alerts = []
    rows = []
    with localcontext() as ctx:
        # 32 integer digits plus input scale, one transition per period and recovery.
        ctx.prec = 34 + 18 * (count + 2)
        ctx.rounding = ROUND_HALF_UP
        result = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, periods=count,
                      initial_total=money(sum(balances.values(), ZERO)),
                      loss_limit=None if limit is None else format(limit, "f"),
                      alerts=alerts, timeline=rows)
        for g, row in matrix.items():
            total = sum(row.values(), ZERO)
            if total != ONE:
                alerts.append(dict(level="CRITICAL", code="ROW_SUM", grade=g,
                                   message=f"{g} 行概率合计为 {total:f}，应等于 1"))
        if matrix["D"]["D"] != ONE or any(matrix["D"][g] for g in balances):
            alerts.append(dict(level="CRITICAL", code="DEFAULT_NOT_ABSORBING", grade="D",
                               message="D 必须以概率 1 留在 D，其他去向概率均为 0"))
        if alerts:
            return result

        cumulative = ZERO
        for period in range(1, count + 1):
            surviving = dict.fromkeys(balances, ZERO)
            defaults = recovered = ZERO
            for origin, amount in balances.items():
                row = matrix[origin]
                for dest in surviving:
                    surviving[dest] += amount * row[dest]
                new = amount * row["D"]
                defaults += new
                recovered += new * rates[origin]
            loss = defaults - recovered
            cumulative += loss
            balances = surviving
            rows.append(dict(period=period, balances={g: money(v) for g, v in balances.items()},
                             surviving=money(sum(balances.values(), ZERO)),
                             new_defaults=money(defaults), recovered=money(recovered),
                             loss=money(loss), cumulative_loss=money(cumulative)))
            if limit is not None and cumulative >= limit:
                over = cumulative > limit
                alerts.append(dict(level="CRITICAL" if over else "WARNING",
                                   code="LOSS_OVER" if over else "LOSS_AT", period=period,
                                   message=f"第 {period} 期累计损失{'超过' if over else '达到'}拟议限额（舍入前比较）"))
    return result


def build_demo_data():
    return dict(periods=3, exposures={"A": 8000, "B": 2000},
                transition={"A": {"A": "0.8", "B": "0.2", "D": 0},
                            "B": {"A": "0.1", "B": "0.8", "D": "0.1"},
                            "D": {"A": 0, "B": 0, "D": 1}},
                recovery={"A": "0.6", "B": "0.4"}, loss_limit=312)


def render_markdown(report):
    limit = report["loss_limit"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数状态：{POLICY}",
             f"期初敞口 {report['initial_total']}，共 {report['periods']} 期，"
             f"累计损失限额 {limit if limit is not None else '未设置'}。金额沿用输入单位。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    if not report["timeline"]:
        return "\n".join(lines + ["", "矩阵校验失败，已停止推演。"])
    lines += ["", "## 逐期敞口", "", "|期次|期末分级余额|存续合计|新增违约|回收|当期损失|累计损失|",
              "|---:|---|---:|---:|---:|---:|---:|"]
    for row in report["timeline"]:
        detail = "、".join(f"\x60{g}\x60 {v}" for g, v in row["balances"].items())
        lines.append(f"|{row['period']}|{detail}|{row['surviving']}|{row['new_defaults']}|"
                     f"{row['recovered']}|{row['loss']}|{row['cumulative_loss']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
