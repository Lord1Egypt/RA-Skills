#!/usr/bin/env python3
"""招投标 BOM 分项报价复算与风险提示。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标分项报价表（BOM）单价数量复算、总分项双限价与不平衡报价偏离审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "本工具仅辅助复核，不构成最终审计结论，请按招标文件人工核验。"
ZERO = D("0")
HUNDRED = D("100")
CENT = D("0.01")
DEFAULT_THRESHOLD = D("20")


def fields(obj, path, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError(f"{path} 对象字段缺失或多余")


def number(value, path, *, places=6, digits=15, low=ZERO, high=None):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{path} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,35}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{path} 十进制格式无效")
    n = D(value)
    if (not n.is_finite() or n.as_tuple().exponent < -places or n.adjusted() >= digits
            or (low is not None and n < low) or (high is not None and n > high)):
        raise ValueError(f"{path} 超出范围或精度")
    return n if n else ZERO


def fixed(n, quantum=None):
    if quantum is not None:
        n = n.quantize(quantum, rounding=ROUND_HALF_UP)
    return format(n if n else n.copy_abs(), "f")


def amount(n):
    return fixed(n, CENT)


def calculate(data):
    # 数量和单价各最多 21 位有效数字，税率最多 9 位，另留汇总和除法余量。
    with localcontext(Context(prec=80, rounding=ROUND_HALF_UP)):
        return _calculate(data)


def _calculate(data):
    fields(data, "根", ("items", "grand_total", "total_budget_cap"), ("deviation_threshold_pct",))
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 10000:
        raise ValueError("items 必须包含 1 至 10000 行")
    grand = number(data["grand_total"], "grand_total", places=2, digits=35, low=None)
    budget = number(data["total_budget_cap"], "total_budget_cap", places=2, digits=35)
    threshold = number(data.get("deviation_threshold_pct", DEFAULT_THRESHOLD),
                       "deviation_threshold_pct", high=HUNDRED)
    rows, alerts, seen = [], [], set()
    reported = computed = ZERO

    def alert(level, code, message, item_id=None):
        alerts.append(dict(level=level, code=code, item_id=item_id, message=message))

    for index, item in enumerate(items):
        path = f"items[{index}]"
        fields(item, path, ("item_id", "qty", "unit_price", "line_total", "benchmark_price",
                            "item_cap"), ("tax_rate",))
        key = item["item_id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", key):
            raise ValueError(f"{path}.item_id 格式无效")
        if key in seen:
            raise ValueError(f"{path}.item_id 重复")
        seen.add(key)
        qty = number(item["qty"], path + ".qty")
        price = number(item["unit_price"], path + ".unit_price", low=None)
        tax = number(item.get("tax_rate", ZERO), path + ".tax_rate", high=D("1"))
        benchmark = number(item["benchmark_price"], path + ".benchmark_price")
        if not qty or not benchmark:
            raise ValueError(f"{path} 数量和基准价必须大于零")
        line = number(item["line_total"], path + ".line_total", places=2, digits=35, low=None)
        cap = item["item_cap"]
        fields(cap, path + ".item_cap", (), ("unit_price", "line_total"))
        if not cap:
            raise ValueError(f"{path}.item_cap 至少提供一种限价")
        limits = {}
        actual = (qty * price * (D("1") + tax)).quantize(CENT, rounding=ROUND_HALF_UP)
        reported += line
        computed += actual
        if line != actual:
            alert("CRITICAL", "LINE_MISMATCH", f"申报 {amount(line)}，复算 {amount(actual)}", key)
        if "unit_price" in cap:
            limit = number(cap["unit_price"], path + ".item_cap.unit_price")
            limits["unit_price"] = fixed(limit)
            if price > limit:
                alert("CRITICAL", "UNIT_CAP", f"单价 {fixed(price)} 超限 {fixed(limit)}", key)
        if "line_total" in cap:
            limit = number(cap["line_total"], path + ".item_cap.line_total", places=2, digits=35)
            limits["line_total"] = amount(limit)
            if max(line, actual) > limit:
                alert("CRITICAL", "LINE_CAP", f"申报或复算行金额超过上限 {amount(limit)}", key)
        if price <= ZERO:
            alert("CRITICAL", "NONPOSITIVE_PRICE", f"单价 {fixed(price)} 未大于零", key)
        # 用交叉乘法判定，避免显示精度掩盖刚刚越界的报价。
        numerator = (price - benchmark) * HUNDRED
        deviation = fixed(numerator / benchmark, D("0.000001"))
        if abs(numerator) > benchmark * threshold:
            direction = "高于" if numerator > ZERO else "低于"
            alert("WARNING", "DEVIATION", f"单价{direction}基准，偏离绝对值超过 {fixed(threshold)}%", key)
        rows.append(dict(item_id=key, qty=fixed(qty), unit_price=fixed(price), tax_rate=fixed(tax),
                         benchmark_price=fixed(benchmark), item_cap=limits, line_total=amount(line),
                         computed_line_total=amount(actual), deviation_pct=deviation))

    if grand != computed or grand != reported:
        alert("CRITICAL", "GRAND_MISMATCH",
              f"申报总价 {amount(grand)}，申报行合计 {amount(reported)}，复算合计 {amount(computed)}")
    if max(grand, reported, computed) > budget:
        alert("CRITICAL", "TOTAL_CAP", f"申报总价、申报行合计或复算合计超过预算 {amount(budget)}")
    return dict(policy=POLICY, disclaimer=DISCLAIMER, deviation_threshold_pct=fixed(threshold),
                grand_total=amount(grand), total_budget_cap=amount(budget),
                reported_lines_total=amount(reported), computed_grand_total=amount(computed),
                items=rows, alerts=alerts)


def build_demo_data():
    return dict(grand_total="1310", total_budget_cap="1300", items=[
        dict(item_id="设备A", qty=2, unit_price=500, tax_rate="0.10", line_total=1100,
             benchmark_price=500, item_cap=dict(unit_price=500, line_total=1100)),
        dict(item_id="配件B", qty=3, unit_price=75, line_total=210,
             benchmark_price=60, item_cap=dict(unit_price=70, line_total=220)),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"偏离阈值 ±{r['deviation_threshold_pct']}%（{r['policy']}）。金额单位为元。",
             "", "## 总价复核", "",
             f"申报总价 {r['grand_total']}，申报行合计 {r['reported_lines_total']}，"
             f"复算合计 {r['computed_grand_total']}，预算上限 {r['total_budget_cap']}。",
             "", "## 分项复算", "",
             "|分项|数量|税前单价|税率（比例）|申报金额|复算金额|单价上限|金额上限|基准价|偏离率|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["items"]:
        cap = row["item_cap"]
        lines.append(f"|`{row['item_id']}`|{row['qty']}|{row['unit_price']}|{row['tax_rate']}|"
                     f"{row['line_total']}|{row['computed_line_total']}|{cap.get('unit_price', '—')}|"
                     f"{cap.get('line_total', '—')}|{row['benchmark_price']}|{row['deviation_pct']}%|")
    lines += ["", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** `{a['code']}` `{a['item_id'] or '全表'}` {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_number(token):
    # 保留零的小数位数，待字段精度校验后再消除负零。
    if not re.fullmatch(r"-?[0-9]{1,35}(?:\.[0-9]{1,6})?", token):
        raise ValueError("JSON 数值格式或精度无效")
    return D(token)


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_int=parse_number, parse_float=parse_number, parse_constant=parse_number)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
