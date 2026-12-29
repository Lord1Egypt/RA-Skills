#!/usr/bin/env python3
"""装配公差链与间隙极限核验。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "装配公差链与间隙极限核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅作装配设计辅助工具，不构成最终审核或验收结论。"


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("数值须为普通十进制数或数字字符串")
    if isinstance(value, Decimal):
        if not value.is_finite() or value.adjusted() >= 32 or value.as_tuple().exponent < -18:
            raise ValueError("十进制数超出范围")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"[+-]?[0-9]{1,32}(?:\.[0-9]{1,18})?", token):
        raise ValueError("十进制数格式错误，整数限 32 位，小数限 18 位")
    result = Decimal(token)
    return result if result else Decimal(0)


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不允许科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_input(source):
    return json.loads(source, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象必须且只能包含 {required}")


def plain(value):
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def calculate(data):
    fields(data, "dimensions clearance_band")
    band = data["clearance_band"]
    fields(band, "min max")
    lower, upper = number(band["min"]), number(band["max"])
    if lower > upper:
        raise ValueError("间隙带下限超过上限")
    dimensions = data["dimensions"]
    if not isinstance(dimensions, list) or not 1 <= len(dimensions) <= 10000:
        raise ValueError("dimensions 必须含 1 至 10000 个尺寸")

    seen = set()
    rows = []
    with localcontext() as ctx:
        # 端点最多 51 位，乘系数后最多 101 位，累加最多再增 4 位。
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        minimum = maximum = Decimal(0)
        for dim in dimensions:
            fields(dim, "id coefficient length tol_lower tol_upper")
            key = dim["id"]
            if (not isinstance(key, str) or not 1 <= len(key) <= 64
                    or key != key.strip() or not all(c.isalnum() or c in "_.- " for c in key)):
                raise ValueError("尺寸 ID 格式无效")
            if key in seen:
                raise ValueError(f"重复尺寸 ID {key}")
            seen.add(key)
            coef = number(dim["coefficient"])
            length = number(dim["length"])
            low = length + number(dim["tol_lower"])
            high = length + number(dim["tol_upper"])
            if low > high:
                raise ValueError(f"{key} 下偏差超过上偏差")
            if length < 0 or low < 0:
                raise ValueError(f"{key} 名义或极限长度为负")
            a, b = sorted((low * coef, high * coef))
            minimum += a
            maximum += b
            rows.append(dict(id=key, coefficient=plain(coef), length_min=plain(low),
                             length_max=plain(high), contribution_min=plain(a),
                             contribution_max=plain(b), width=plain(b - a)))

    rows.sort(key=lambda row: Decimal(row["width"]), reverse=True)
    alerts = []
    if minimum < lower:
        alerts.append(dict(level="CRITICAL", code="BELOW_MIN",
                           message=f"最小间隙 {plain(minimum)} 低于下限 {plain(lower)}"))
    if maximum > upper:
        alerts.append(dict(level="CRITICAL", code="ABOVE_MAX",
                           message=f"最大间隙 {plain(maximum)} 高于上限 {plain(upper)}"))
    return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER,
                clearance_band=dict(min=plain(lower), max=plain(upper)),
                clearance=dict(min=plain(minimum), max=plain(maximum)),
                contributors=rows, alerts=alerts)


def build_demo_data():
    return dict(clearance_band=dict(min="0.1", max="0.4"), dimensions=[
        dict(id="壳体", coefficient=1, length=30, tol_lower="-0.08", tol_upper="0.05"),
        dict(id="隔套", coefficient=-1, length="19.8", tol_lower="-0.04", tol_upper="0.06"),
        dict(id="垫片", coefficient=-2, length=5, tol_lower="-0.01", tol_upper="0.02")])


def render_markdown(report):
    band, gap = report["clearance_band"], report["clearance"]
    lines = [f"# {TITLE}", "", DISCLAIMER, "",
             f"允许间隙带（{POLICY}）为 [{band['min']}, {band['max']}] mm。",
             "", f"**极限间隙** [{gap['min']}, {gap['max']}] mm", "", "## 越界提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}（mm）")
    if not report["alerts"]:
        lines.append("间隙区间完全落在允许带内。")
    lines += ["", "## 按贡献宽度降序排列（mm，系数无量纲）", "",
              "|尺寸 ID|系数|长度区间|贡献区间|宽度|", "|---|---:|---:|---:|---:|"]
    for row in report["contributors"]:
        lines.append("|\x60{id}\x60|{coefficient}|[{length_min}, {length_max}]|"
                     "[{contribution_min}, {contribution_max}]|{width}|".format(**row))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="越界时返回 2")
    args = parser.parse_args(argv)
    try:
        data = (build_demo_data() if args.demo else
                parse_input(args.input.read_text(encoding="utf-8-sig")))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
