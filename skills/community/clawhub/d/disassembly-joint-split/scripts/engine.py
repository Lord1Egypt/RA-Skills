#!/usr/bin/env python3
"""联产品可变现净值分摊。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "联产品可变现净值分摊"
ZERO = D("0")
CENT = D("0.01")
RATIO = D("0.00000001")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，须人工复核，不构成最终审计结论。"


def number(value, key, places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 格式无效，整数部分最多 24 位，小数最多 6 位")
    n = D(token)
    if n < ZERO or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 必须非负且小数最多 {places} 位")
    return n or ZERO


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象字段必须恰为 {required}")


def fixed(value, quantum=CENT):
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def plain(value):
    return format(value.normalize(), "f")


def calculate(data):
    with localcontext() as ctx:
        # 每个乘数最多 30 位，合计最多 1000 项，保留除法舍入所需保护位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "joint_cost products")
    joint = number(data["joint_cost"], "joint_cost")
    products = data["products"]
    if not isinstance(products, list) or not 1 <= len(products) <= 1000:
        raise ValueError("products 须为含 1 至 1000 项的数组")

    rows = []
    net = {}
    alerts = []
    for item in products:
        fields(item, "id units final_price separable_cost")
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,64}", key):
            raise ValueError("id 限 1 至 64 个字母、汉字、数字、下划线、点或短横线")
        if key in net:
            raise ValueError("产品 id 重复")
        units = number(item["units"], "units", 6)
        if not units:
            raise ValueError("units 必须大于零")
        price = number(item["final_price"], "final_price", 6)
        cost = number(item["separable_cost"], "separable_cost")
        sales = units * price
        net[key] = sales - cost
        rows.append(dict(id=key, units=plain(units), final_price=plain(price),
                         separable_cost=fixed(cost), sales_value=plain(sales),
                         nrv=plain(net[key]), weight=None, allocated_joint_cost=None,
                         total_cost=None, unit_cost=None))
        if net[key] < ZERO:
            alerts.append(dict(level="CRITICAL", code="NEGATIVE_NRV", id=key,
                               message="净值为负，无法作为分摊依据。"))

    total = sum(net.values(), ZERO)
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, joint_cost=fixed(joint),
                  total_nrv=plain(total), residual=None, residual_id=None,
                  allocated_total=None, products=rows, alerts=alerts)
    if not total:
        alerts.append(dict(level="CRITICAL", code="ZERO_TOTAL_NRV", id=None,
                           message="净值合计为零，无法计算权重。"))
    if alerts:
        return report

    # 直接用净值作比例计算，避免展示权重的舍入误差进入账面金额。
    shares = {key: (joint * value / total).quantize(CENT, rounding=ROUND_HALF_UP)
              for key, value in net.items()}
    residual = joint - sum(shares.values(), ZERO)
    winner = min(net, key=lambda key: (-net[key], key))
    report.update(residual=fixed(residual), residual_id=winner if residual else None)
    shares[winner] += residual
    if shares[winner] < ZERO:
        alerts.append(dict(level="CRITICAL", code="RESIDUAL_CONFLICT", id=winner,
                           message="尾差集中调整将产生负分摊额。"))
        return report

    for row in rows:
        key = row["id"]
        amount = shares[key]
        cost = amount + D(row["separable_cost"])
        row.update(weight=fixed(net[key] / total, RATIO),
                   allocated_joint_cost=fixed(amount), total_cost=fixed(cost),
                   unit_cost=fixed(cost / D(row["units"])))
    report["allocated_total"] = fixed(sum(shares.values(), ZERO))
    return report


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["policy"], report["disclaimer"], "",
             f"联合成本 {report['joint_cost']} 元，净值合计 {report['total_nrv']} 元。",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} "
                     f"（{alert['id'] or '整批'}）{alert['message']}")
    if report["alerts"]:
        lines.append("暂停整批分摊，表中 — 表示未计算。")
    else:
        lines.append("无预警。")
    if report["residual"] is not None:
        lines += ["", f"尾差 {report['residual']} 元，拟调整对象 {report['residual_id'] or '无'}。"]
    if report["allocated_total"] is not None:
        lines.append(f"分摊合计 {report['allocated_total']} 元。")
    lines += ["", "## 产品明细（金额单位为元）", "",
              "|ID|产量|最终单价|后续加工费|销售额|净值|权重|联合成本分摊额|总成本|单位成本|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    columns = ("id", "units", "final_price", "separable_cost", "sales_value",
               "nrv", "weight", "allocated_joint_cost", "total_cost", "unit_cost")
    for row in report["products"]:
        lines.append("|" + "|".join(row[k] or "—" for k in columns) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def numeric_token(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return D(token)


def parse_json(text):
    return json.loads(text, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def demo():
    return dict(joint_cost=3600, products=[
        dict(id="甲", units=120, final_price=45, separable_cost=600),
        dict(id="乙", units=80, final_price=25, separable_cost=400),
        dict(id="丙", units=10, final_price=12, separable_cost=150),
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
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
