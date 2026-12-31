#!/usr/bin/env python3
"""电池循环雨流深度分箱。"""

import argparse
import json
import re
import sys
from bisect import bisect_right
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "电池循环雨流深度分箱"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅作辅助工具，不构成最终审计结论或电池寿命评估。"
ZERO, HALF, ONE, MAX = map(D, ("0", "0.5", "1", "100"))


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，最多 12 位小数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def percent(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or not ZERO <= n <= MAX or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 须在 0 至 100 之间，最多 12 位小数")
    return n if n else ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def validate_bins(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("bins 必须为非空数组")
    seen = set()
    start = ZERO
    bins = []
    for row in rows:
        fields(row, "id lower upper level")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", name):
            raise ValueError("分箱 id 格式无效")
        if name in seen:
            raise ValueError("分箱 id 重复")
        seen.add(name)
        if row["level"] not in ("OK", "WARNING", "CRITICAL"):
            raise ValueError("分箱 level 无效")
        lower = percent(row["lower"], "lower")
        upper = percent(row["upper"], "upper")
        if lower != start or lower >= upper:
            raise ValueError("分箱须从 0 连续递增，不得重叠或留空")
        bins.append(dict(id=name, lower=lower, upper=upper, level=row["level"],
                         full_cycles=ZERO, half_cycles=ZERO, throughput=ZERO))
        start = upper
    if start != MAX:
        raise ValueError("最后一箱须终止于 100")
    return bins


def reversals(samples):
    if not isinstance(samples, list) or len(samples) < 2:
        raise ValueError("soc_pct 至少需要两个按时间排列的读数")
    points = []
    for i, raw in enumerate(samples):
        value = percent(raw, f"soc_pct[{i}]")
        if points and points[-1] == value:
            continue
        if len(points) >= 2 and (points[-1] > points[-2]) == (value > points[-1]):
            points[-1] = value
        else:
            points.append(value)
    return points


def rainflow(points):
    """逐项返回深度和权重，保留开放记录两端的半循环。"""
    stack = []
    for point in points:
        stack.append(point)
        while len(stack) >= 3:
            a, b, c = stack[-3:]
            depth = abs(b - a)
            if abs(c - b) < depth:
                break
            if len(stack) == 3:
                yield depth, HALF
                del stack[0]
            else:
                yield depth, ONE
                del stack[-3:-1]
    for a, b in zip(stack, stack[1:]):
        yield abs(b - a), HALF


def plain(value):
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def summarize(row, reference):
    row["cycles"] = row["full_cycles"] + HALF * row["half_cycles"]
    row["normalized_cycles"] = (row["throughput"] / reference).quantize(
        D("0.000001"), rounding=ROUND_HALF_UP)
    return {k: plain(v) if isinstance(v, D) else v for k, v in row.items()}


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "soc_pct bins reference_depth")
        reference = percent(data["reference_depth"], "reference_depth")
        if not reference:
            raise ValueError("reference_depth 必须大于 0")
        bins = validate_bins(data["bins"])
        starts = [row["lower"] for row in bins]
        points = reversals(data["soc_pct"])
        for depth, weight in rainflow(points):
            row = bins[bisect_right(starts, depth) - 1]
            row["full_cycles" if weight == ONE else "half_cycles"] += ONE
            row["throughput"] += depth * weight
        totals = {k: sum((row[k] for row in bins), ZERO)
                  for k in ("full_cycles", "half_cycles", "throughput")}
        alerts = [dict(level=row["level"], bin_id=row["id"]) for row in bins
                  if row["throughput"] and row["level"] != "OK"]
        return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER,
                    reference_depth=plain(reference), reversals=[plain(p) for p in points],
                    bins=[summarize(row, reference) for row in bins],
                    totals=summarize(totals, reference), alerts=alerts)


def build_demo_data():
    return dict(soc_pct=[10, 50, 90, 90, 70, 80, 20, 95, 5], reference_depth=100,
                bins=[dict(id="浅", lower=0, upper=30, level="OK"),
                      dict(id="中", lower=30, upper=80, level="WARNING"),
                      dict(id="深", lower=80, upper=100, level="CRITICAL")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"分箱、等级与参考深度均为{POLICY}。参考深度为 {report['reference_depth']} 个百分点。",
             "", "## 端点与反转点（%）", "", " → ".join(report["reversals"]),
             "", "## 深度分箱", "",
             "|分箱|深度（百分点）|拟议等级|整循环数|半循环段数|加权循环数|深度吞吐量（百分点）|归一化循环数|",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for row in report["bins"] + [report["totals"]]:
        prefix = "|合计|—|—|"
        if "id" in row:
            end = "]" if row["upper"] == "100" else ")"
            prefix = f"|`{row['id']}`|[{row['lower']}, {row['upper']}{end}|{row['level']}|"
        lines.append(prefix + f"{row['full_cycles']}|{row['half_cycles']}|{row['cycles']}|"
                     f"{row['throughput']}|{row['normalized_cycles']}|")
    lines += ["", "## 提示", ""]
    lines.extend(f"- **{a['level']}** 命中分箱 `{a['bin_id']}`" for a in report["alerts"])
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
    parser.add_argument("--strict-exit", action="store_true", help="命中严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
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
