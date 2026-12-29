#!/usr/bin/env python3
"""产品漏斗、队列留存与独立分组比例差审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from math import isqrt
from pathlib import Path

TITLE = "产品转化漏斗流失定位、留存队列矩阵（D1/D7/D30）与阶段留存拐点确定性审计器"
NOTICE = "仅作辅助分析工具，不构成最终审计结论。独立样本 Z 检验及区间为正态近似，小样本或极端比例需复核。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
Z95 = D("1.95996398454005423552")
DAYS = ("D1", "D7", "D14", "D30")
MONTHS = tuple(f"M{i}" for i in range(1, 13))


def fixed(value):
    if value is None:
        return None
    rounded = value.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def percent(x, n):
    return fixed(HUNDRED * x / n) if n else None


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, threshold=False):
    if isinstance(v, bool) or not isinstance(v, (int, D, str)):
        raise ValueError("需要十进制数")
    if isinstance(v, D) and v.is_zero() and not threshold:
        return ZERO
    if len(str(v)) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", str(v)):
        raise ValueError("十进制格式无效")
    n = D(v)
    if not n.is_finite() or n < ZERO:
        raise ValueError("数值须非负且有限")
    if threshold:
        if n > HUNDRED or n.as_tuple().exponent < -6:
            raise ValueError("阈值限 0 到 100，最多六位小数")
    elif n > D("999999999999999") or n != n.to_integral_value():
        raise ValueError("人数须为最多十五位的非负整数")
    return abs(n) if n else ZERO


def array(values, low, high):
    if not isinstance(values, list) or not low <= len(values) <= high:
        raise ValueError(f"数组长度须在 {low} 至 {high}")
    return values


def identifier(v, seen):
    if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,48}", v):
        raise ValueError("标识无效")
    if v in seen:
        raise ValueError("标识重复")
    seen.add(v)
    return v


def funnel(counts, stages, group, alerts):
    array(counts, len(stages), len(stages))
    values = [number(x) for x in counts]
    if not values[0]:
        raise ValueError("漏斗首步须有用户")
    rows, metrics = [], {}
    worst, largest, valid = None, ZERO, True
    for i, (stage, x) in enumerate(zip(stages, values)):
        prev = values[i - 1] if i else x
        lost = prev - x
        if lost < ZERO:
            valid = False
            alerts.append(dict(level="CRITICAL", code="TRACKING_INCREASE", group=group,
                               at=stage, message="人数倒增，核查埋点与去重口径"))
        if lost > largest:
            largest, worst = lost, stage
        rows.append(dict(stage=stage, users=int(x), drop=int(lost),
                         step_pct=percent(x, prev), cumulative_pct=percent(x, values[0])))
        if i:
            metrics["step", stage] = (x, prev)
            metrics["cumulative", stage] = (x, values[0])
    return rows, worst if valid else None, metrics if valid else {}


def retention(cohorts, periods, group, limit, alerts):
    seen, matrix, metrics = set(), [], {}
    totals = [ZERO] * len(periods)
    bases = [ZERO] * len(periods)
    for row in array(cohorts, 1, 1000):
        fields(row, "id size retained")
        key = identifier(row["id"], seen)
        size = number(row["size"])
        if not size:
            raise ValueError("队列规模须为正")
        cells = []
        for i, raw in enumerate(array(row["retained"], 1, len(periods))):
            x = number(raw)
            if x > size:
                raise ValueError("留存人数超过队列规模")
            totals[i] += x
            bases[i] += size
            cells.append(dict(period=periods[i], retained=int(x), pct=percent(x, size)))
        matrix.append(dict(id=key, size=int(size), cells=cells))

    curve = []
    for i, (p, x, n) in enumerate(zip(periods, totals, bases)):
        if not n:
            break
        metrics["retention", p] = (x, n)
        slope = delta = None
        if i:
            gap = D(p[1:]) - D(periods[i - 1][1:])
            # Cross-products avoid subtracting rounded rates at the policy boundary.
            change = HUNDRED * (x * bases[i - 1] - totals[i - 1] * n)
            denom = n * bases[i - 1]
            delta = change / denom
            slope = change / (denom * gap)
        curve.append(dict(period=p, retained=int(x), base=int(n), pct=percent(x, n),
                          delta_pp=fixed(delta), slope_pp=fixed(slope)))
    if len(curve) >= 2:
        last = curve[-1]
        if not last["retained"]:
            alerts.append(dict(level="CRITICAL", code="TERMINAL_ZERO", group=group,
                               at=last["period"], message="末次观测加权留存为零"))
        elif abs(change) <= limit * denom * gap:
            alerts.append(dict(level="WARN", code="FLAT", group=group,
                               at=last["period"], message="末段加权留存曲线趋平"))
    return matrix, curve, metrics


def pooled_z(cross, n, m, successes):
    """Return the six-place Z string and the unrounded two-sided decision."""
    n, m, successes = int(n), int(m), int(successes)
    # Z² is an exact ratio of integers, even for aggregated cohort counts.
    numerator = int(cross)**2 * (n + m)
    denominator = n * m * successes * (n + m - successes)
    if not denominator:
        return None, False

    critical_num, critical_den = Z95.as_integer_ratio()
    significant = numerator * critical_den**2 > denominator * critical_num**2
    # floor(|Z| * 10^7) preserves the deciding digit for six-place ROUND_HALF_UP.
    digits = isqrt(numerator * 10**14 // denominator)
    return fixed(D(-digits if cross < ZERO else digits).scaleb(-7)), significant


def compare(a, b):
    x, n = a
    y, m = b
    if not n or not m:
        return dict(lift_pp=None, z=None, low_pp=None, high_pp=None, status="NO_BASE")
    cross = y * n - x * m
    diff = cross / (n * m)
    z, significant = pooled_z(cross, n, m, x + y)
    variance = x * (n - x) / n**3 + y * (m - y) / m**3
    radius = Z95 * variance.sqrt()
    return dict(lift_pp=fixed(HUNDRED * diff), z=z,
                low_pp=fixed(HUNDRED * max(-ONE, diff - radius)) if variance else None,
                high_pp=fixed(HUNDRED * min(ONE, diff + radius)) if variance else None,
                status="DEGENERATE" if not variance else
                ("SIGNIFICANT" if significant else "NS"))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "stages periods groups", "flat_pp")
    limit = number(data.get("flat_pp", "0.1"), threshold=True)
    stages = array(data["stages"], 2, 100)
    seen = set()
    for name in stages:
        identifier(name, seen)
    periods = array(data["periods"], 2, 12)
    if not any([p for p in axis if p in periods] == periods for axis in (DAYS, MONTHS)):
        raise ValueError("观察期须同单位、严格递增且在允许范围内")
    groups, alerts, comparisons = [], [], []
    ids = set()
    for g in array(data["groups"], 1, 100):
        fields(g, "id counts cohorts")
        name = identifier(g["id"], ids)
        rows, worst, metrics = funnel(g["counts"], stages, name, alerts)
        matrix, curve, rates = retention(g["cohorts"], periods, name, limit, alerts)
        metrics.update(rates)
        if not groups:
            baseline = metrics
        else:
            for key, pair in baseline.items():
                if key in metrics:
                    comparisons.append(dict(base=groups[0]["id"], target=name,
                                            kind=key[0], at=key[1], **compare(pair, metrics[key])))
        groups.append(dict(id=name, funnel=rows, bottleneck=worst, matrix=matrix, curve=curve))
    return dict(policy=POLICY, flat_pp=fixed(limit), confidence_pct="95", disclaimer=NOTICE,
                periods=periods, groups=groups, comparisons=comparisons, alerts=alerts)


def build_demo_data():
    return dict(stages=["访问", "注册", "激活"], periods=list(DAYS), groups=[
        dict(id="渠道甲", counts=[1000, 600, 360], cohorts=[
            dict(id="首批", size=600, retained=[300, 180, 120, 114]),
            dict(id="次批", size=400, retained=[160, 100])]),
        dict(id="渠道乙", counts=[900, 630, 420], cohorts=[
            dict(id="首批", size=900, retained=[450, 240, 150, 90])]),
        dict(id="待核组", counts=[500, 250, 280], cohorts=[
            dict(id="首批", size=500, retained=[200, 80, 20, 0])])])


def render_markdown(r):
    def label(value):
        # Validated identifiers and periods cannot contain backticks.
        return f"`{value}`"

    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{POLICY}，趋平阈值 {r['flat_pp']} 百分点/天或月，双侧置信度 95%。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} "
                     f"{label(a['group'])} / {label(a['at'])}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")

    def table(header, rows):
        lines.extend(["", "|" + header + "|", "|---" * len(header.split("|")) + "|"])
        for row in rows:
            lines.append("|" + "|".join("—" if v is None else str(v) for v in row) + "|")

    for g in r["groups"]:
        worst = label(g["bottleneck"]) if g["bottleneck"] else "无或不可判定"
        lines.extend(["", f"## {label(g['id'])}", "", f"最大流失目标阶段为 {worst}"])
        table("阶段|人数|流失|环比转化 %|累计转化 %",
              ((label(s["stage"]), s["users"], s["drop"], s["step_pct"], s["cumulative_pct"])
               for s in g["funnel"]))
        lines.extend(["", "### 留存矩阵（%）"])
        table("队列|规模|" + "|".join(r["periods"]),
              ([label(c["id"]), c["size"]] + [v["pct"] for v in c["cells"]]
               + [None] * (len(r["periods"]) - len(c["cells"])) for c in g["matrix"]))
        lines.extend(["", "### 加权曲线"])
        table("观察期|留存人数|基数|留存 %|变化（百分点）|日或月斜率",
              (c.values() for c in g["curve"]))
    lines.extend(["", "## 分组比较（目标减基准，百分点）", ""])
    if r["comparisons"]:
        table("基准|目标|指标|位置|提升|Z|下界|上界|状态",
              ((label(c["base"]), label(c["target"]), c["kind"], label(c["at"]),
                c["lift_pp"], c["z"], c["low_pp"], c["high_pp"], c["status"])
               for c in r["comparisons"]))
    else:
        lines.append("无可比较指标。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity") or len(token) > 32:
        raise ValueError("仅接受普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，仅单独的 - 表示标准输入，./- 表示文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            # Path normalization would collapse an explicit ./- into the stdin sentinel.
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == "-"
                   else Path(args.input).read_text(encoding="utf-8-sig"))
            data = json.loads(raw, object_pairs_hook=unique_object, parse_float=literal,
                              parse_int=literal, parse_constant=literal)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


def entrypoint():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())


if __name__ == "__main__":
    entrypoint()
