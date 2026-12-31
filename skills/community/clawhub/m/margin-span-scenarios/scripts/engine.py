#!/usr/bin/env python3
"""组合情景扫描保证金核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "组合情景扫描保证金核算"
POLICY = "权重、空头最低额及资金比较参数均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或结算依据。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
PLAIN = r"-?(?:0|[1-9][0-9]{0,31})(?:\.[0-9]{1,12})?"


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(PLAIN, token):
        raise ValueError(f"{key} 须为普通十进制，整数最多32位，小数最多12位")
    result = Decimal(token)
    return result if result else ZERO


class NumericToken(str):
    pass


def raw_number(token):
    number(token)
    # 保留原始小数文本，避免极小数经 Decimal 转为指数形式。
    return NumericToken(token)


def reject_constant(token):
    raise ValueError("禁止非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def identifier(value):
    if type(value) is not str or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("标识须为1至64个字母、数字、下划线、点或短横线")
    return value


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO.quantize(CENT), "f")


def calculate(data):
    with localcontext() as ctx:
        # 四因子各最多44位有效数字，另留汇总进位空间。
        ctx.prec = 210
        ctx.rounding = ROUND_HALF_UP
        return scan(data)


def scan(data):
    fields(data, "weights positions", "available_margin")
    if not isinstance(data["weights"], dict) or not data["weights"]:
        raise ValueError("weights 须为非空对象")
    weights = {identifier(k): number(v, "weight") for k, v in data["weights"].items()}
    if any(w < ZERO for w in weights.values()):
        raise ValueError("权重不可为负")
    positions = data["positions"]
    if not isinstance(positions, list) or not positions:
        raise ValueError("positions 须为非空数组")

    profits = dict.fromkeys(weights, ZERO)
    seen = set()
    floor = ZERO
    for row in positions:
        fields(row, "id quantity multiplier moves short_floor")
        key = identifier(row["id"])
        if key in seen:
            raise ValueError("持仓标识重复")
        seen.add(key)
        quantity = number(row["quantity"], "quantity")
        multiplier = number(row["multiplier"], "multiplier")
        minimum = number(row["short_floor"], "short_floor")
        if multiplier <= ZERO or minimum < ZERO:
            raise ValueError("乘数须为正，单份空头最低额不可为负")
        moves = row["moves"]
        if not isinstance(moves, dict) or moves.keys() != weights.keys():
            raise ValueError("每笔 moves 必须与 weights 的情景完全一致")
        floor += max(-quantity, ZERO) * minimum
        exposure = quantity * multiplier
        for shock in weights:
            profits[shock] += exposure * number(moves[shock], "move")

    losses = {s: max(ZERO, -profits[s] * weights[s]) for s in weights}
    risk = max(losses.values())
    worst = sorted(s for s in weights if risk and losses[s] == risk)
    required = max(risk, floor)
    available = None
    alerts = []
    if "available_margin" in data:
        available = number(data["available_margin"], "available_margin")
        if available < ZERO:
            raise ValueError("可用保证金不可为负")
        if available < required:
            alerts.append(dict(level="CRITICAL", code="MARGIN_SHORTFALL",
                               message="可用保证金低于未舍入的应需保证金。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                scenarios=[dict(shock=s, weight=plain(weights[s]), profit=money(profits[s]),
                                weighted_loss=money(losses[s])) for s in sorted(weights)],
                scan_risk=money(risk), short_minimum=money(floor),
                required_margin=money(required), worst_shocks=worst,
                binding_shocks=worst if risk >= floor else [],
                floor_binding=bool(floor and floor >= risk),
                available_margin=None if available is None else money(available),
                alerts=alerts)


def build_demo_data():
    return dict(weights={"上行": "1", "下行": "0.8"},
                positions=[
                    dict(id="合约A", quantity=3, multiplier=100, short_floor=0,
                         moves={"上行": 4, "下行": -5}),
                    dict(id="期权B", quantity=-2, multiplier=100, short_floor=300,
                         moves={"下行": "-1.5", "上行": 3})],
                available_margin=800)


def render_markdown(r):
    def labels(keys):
        return "、".join(f"`{s}`" for s in keys) or "无"

    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "",
             "## 核算结果", "", f"- 应需保证金 **{r['required_margin']}**",
             f"- 扫描风险 {r['scan_risk']}，最差情景 {labels(r['worst_shocks'])}",
             f"- 空头最低额 {r['short_minimum']}，是否生效 {'是' if r['floor_binding'] else '否'}",
             f"- 约束情景 {labels(r['binding_shocks'])}",
             f"- 可用保证金 {r['available_margin'] or '未提供，未比较'}",
             "", "## 情景明细", "", "|情景|权重|组合损益|加权损失|", "|---|---:|---:|---:|"]
    for row in r["scenarios"]:
        lines.append("|`{shock}`|{weight}|{profit}|{weighted_loss}|".format(**row))
    lines += ["", "## 风险提示", "", "比较使用未舍入金额。"]
    lines.extend("- **{level}** {code} {message}".format(**a) for a in r["alerts"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
