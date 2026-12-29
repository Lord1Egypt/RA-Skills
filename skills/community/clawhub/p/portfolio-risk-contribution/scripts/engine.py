#!/usr/bin/env python3
"""组合波动风险贡献拆解。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "组合波动风险贡献拆解"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或投资建议。"
ZERO = D(0)


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    # Decimal may display a valid small literal in exponent form.
    token = format(value, "f") if isinstance(value, D) else str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?", token):
        raise ValueError(f"{key} 需为普通十进制，整数和小数各最多 36 位")
    return D(token) or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=number, parse_int=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def validate(data):
    if not isinstance(data, dict) or set(data) != {"exposures", "covariance"}:
        raise ValueError("仅需 exposures 和 covariance 两个字段")
    positions = data["exposures"]
    if not isinstance(positions, list) or not 1 <= len(positions) <= 500:
        raise ValueError("exposures 须含 1 至 500 项")
    ids, weights = [], []
    for i, item in enumerate(positions):
        if not isinstance(item, dict) or set(item) != {"id", "value"}:
            raise ValueError(f"exposures[{i}] 仅需 id 和 value")
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,64}", key):
            raise ValueError(f"exposures[{i}].id 格式无效")
        if key in ids:
            raise ValueError("id 重复")
        ids.append(key)
        weights.append(number(item["value"], f"exposures[{i}].value"))
    matrix = data["covariance"]
    n = len(ids)
    if not isinstance(matrix, list) or len(matrix) != n or any(
            not isinstance(row, list) or len(row) != n for row in matrix):
        raise ValueError(f"covariance 须为 {n} × {n} 方阵")
    rows = [[number(v, f"covariance[{i}][{j}]") for j, v in enumerate(row)]
            for i, row in enumerate(matrix)]
    if any(row[i] < ZERO for i, row in enumerate(rows)):
        raise ValueError("协方差对角线不可为负")
    return ids, weights, rows


def plain(value):
    return format(value or ZERO, "f")


def rounded(value):
    if value is None:
        return None
    result = value.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(result if result else result.copy_abs(), "f")


def dot(left, right):
    return sum((x * y for x, y in zip(left, right)), ZERO)


def calculate(data):
    ids, weights, rows = validate(data)
    alerts = []
    mismatch = next(((i, j) for i, row in enumerate(rows)
                     for j in range(i) if row[j] != rows[j][i]), None)
    if mismatch:
        i, j = mismatch
        alerts.append(dict(level="CRITICAL", code="ASYMMETRIC_COVARIANCE",
                           message=f"矩阵不对称，首处冲突为 [{i}][{j}] 与 [{j}][{i}]，"
                                   "按原矩阵计算的结果仅供排查。"))
    with localcontext() as ctx:
        # Three factors of up to 72 digits and two sums of at most 500 terms.
        ctx.prec = 384
        ctx.rounding = ROUND_HALF_UP
        marginal = [dot(row, weights) for row in rows]
        variance = dot(weights, marginal)
        if variance <= ZERO:
            alerts.append(dict(level="CRITICAL", code="NONPOSITIVE_VARIANCE",
                               message="组合方差非正，无法拆解贡献。"))
        volatility = variance.sqrt() if variance >= ZERO else None
        items = []
        for key, weight, m in zip(ids, weights, marginal):
            contribution = weight * m / volatility if volatility else None
            items.append(dict(id=key, exposure=plain(weight), marginal_covariance=rounded(m),
                              contribution=rounded(contribution)))
        return dict(skill_id="420_portfolio_risk_contribution", policy=POLICY,
                    disclaimer=NOTICE, variance=rounded(variance),
                    volatility=rounded(volatility), items=items, alerts=alerts)


def build_demo_data():
    return dict(exposures=[dict(id="资产_A", value=100), dict(id="对冲_B", value=-20)],
                covariance=[["0.04", "0.012"], ["0.010", "0.025"]])


def render_markdown(report):
    def show(value):
        return "不可用" if value is None else value

    lines = [f"# {TITLE}", "", report["disclaimer"], f"政策参数：{report['policy']}",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 组合与分项", "",
                  f"方差 {report['variance']}，波动率 {show(report['volatility'])}。",
                  "", "|标识|敞口|边际协方差|波动贡献|", "|---|---:|---:|---:|"])
    for item in report["items"]:
        lines.append(f"|`{item['id']}`|{item['exposure']}|{item['marginal_covariance']}|"
                     f"{show(item['contribution'])}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
