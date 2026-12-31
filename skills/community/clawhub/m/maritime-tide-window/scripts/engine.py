#!/usr/bin/env python3
"""船舶潮窗连续通航测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "船舶潮窗连续通航测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审核或通航许可。时刻显示至多 12 位小数，边界判定以未舍入值为准。"
REQUIRED = {"chart_depth_m", "draft_m", "squat_m", "clearance_floor_m", "transit_minutes", "knots"}
PLAN = "departure_min"


def number(value, key, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 仅支持普通十进制，整数最多 24 位，小数最多 12 位")
    n = D(token)
    if not signed and n < 0:
        raise ValueError(f"{key} 不得为负")
    return n if n else D(0)


def parse_token(token):
    if "e" in token.lower():
        raise ValueError("不支持科学计数法")
    return number(token, "JSON", signed=True)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_token,
                      parse_int=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def validate_knots(rows):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("knots 至少需要两个潮位点")
    seen = set()
    points = []
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"id", "minute", "height_m"}:
            raise ValueError("潮位点须包含且仅包含 id、minute、height_m")
        label = row["id"]
        if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", label):
            raise ValueError("潮位点 id 无效")
        if label in seen:
            raise ValueError("潮位点 id 重复")
        seen.add(label)
        t = number(row["minute"], "minute")
        if points and t <= points[-1][0]:
            raise ValueError("minute 必须严格递增")
        points.append((t, number(row["height_m"], "height_m", signed=True)))
    return points


def safe_intervals(points, floor):
    # 时刻用 Decimal 分子、正分母表示，循环小数只在展示时做除法。
    intervals = []
    for (t, h), (u, k) in zip(points, points[1:]):
        if max(h, k) < floor:
            continue
        start, end = (t, D(1)), (u, D(1))
        if min(h, k) < floor:
            span = abs(k - h)
            crossing = (t * span + (u - t) * abs(floor - h), span)
            if h < floor:
                start = crossing
            else:
                end = crossing
        if intervals and le(start, intervals[-1][1]):
            intervals[-1] = (intervals[-1][0], end)
        else:
            intervals.append((start, end))
    return intervals


def le(a, b):
    return a[0] * b[1] <= b[0] * a[1]


def show(n, denominator=D(1)):
    rounded = (n / denominator).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 每项最多 36 位有效数字，比较涉及至多三个因子及加减进位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    if not isinstance(data, dict) or not REQUIRED <= data.keys() <= REQUIRED | {PLAN}:
        raise ValueError("顶层字段缺失或多余")
    depth = number(data["chart_depth_m"], "chart_depth_m")
    draft = number(data["draft_m"], "draft_m")
    if not draft:
        raise ValueError("draft_m 必须为正")
    squat = number(data["squat_m"], "squat_m")
    clearance = number(data["clearance_floor_m"], "clearance_floor_m")
    duration = number(data["transit_minutes"], "transit_minutes")
    plan = number(data[PLAN], PLAN) if PLAN in data else None
    floor = draft + squat + clearance - depth
    points = validate_knots(data["knots"])
    windows = []
    feasible = False
    matched = False
    alerts = []
    for start, end in safe_intervals(points, floor):
        latest = (end[0] - duration * end[1], end[1])
        fits = le(start, latest)
        feasible |= fits
        if fits and plan is not None and le(start, (plan, D(1))) and le((plan, D(1)), latest):
            matched = True
        windows.append(dict(start_min=show(*start), end_min=show(*end),
                            earliest_min=show(*start) if fits else None,
                            latest_min=show(*latest) if fits else None))
    if not feasible:
        alerts.append(dict(level="CRITICAL", code="NO_WINDOW", message="观测范围内无足够长的连续潮窗。"))
    elif plan is not None and not matched:
        alerts.append(dict(level="CRITICAL", code="PLAN_CONFLICT", message="拟出发时刻无法在同一潮窗内完成通航。"))
    if not duration:
        alerts.append(dict(level="WARNING", code="ZERO_DURATION", message="时长为零，仅检查瞬时潮位。"))
    return dict(policy=POLICY, disclaimer=NOTICE, minimum_tide_m=show(floor),
                transit_minutes=show(duration), departure_min=show(plan) if plan is not None else None,
                departure_feasible=matched if plan is not None else None, windows=windows, alerts=alerts)


def build_demo_data():
    return dict(chart_depth_m="8.5", draft_m="9", squat_m="0.3", clearance_floor_m="0.7",
                transit_minutes=60, departure_min=91,
                knots=[dict(id="A", minute=0, height_m=1), dict(id="B", minute=90, height_m="2.5"),
                       dict(id="C", minute=180, height_m=1)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"限值均为{r['policy']}。{r['disclaimer']}", "",
             f"最低潮位 {r['minimum_tide_m']} 米，通航用时 {r['transit_minutes']} 分钟。", "",
             "## 连续潮窗与可出发时刻（相对分钟）", "",
             "|潮窗起点|潮窗终点|最早出发|最晚出发|", "|---:|---:|---:|---:|"]
    for w in r["windows"]:
        lines.append(f"|{w['start_min']}|{w['end_min']}|{w['earliest_min'] or '时长不足'}|{w['latest_min'] or '—'}|")
    if not r["windows"]:
        lines.append("|无潮窗|—|—|—|")
    if r["departure_min"] is not None:
        result = "可行" if r["departure_feasible"] else "不可行"
        lines.extend(["", f"拟在第 {r['departure_min']} 分钟出发，测算结果为{result}。"])
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_data(args.input))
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
