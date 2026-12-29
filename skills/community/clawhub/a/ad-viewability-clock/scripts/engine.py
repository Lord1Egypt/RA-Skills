#!/usr/bin/env python3
"""广告连续可视时长核验。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "广告连续可视时长核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，须人工复核，不构成最终审计结论。"
ZERO = D("0")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", token):
        raise ValueError("须为普通十进制数，整数最多 30 位，小数最多 18 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    n = value if isinstance(value, D) else parse_number(str(value))
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 30
            or not -18 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 超出非负十进制数范围")
    return n if n else ZERO


def fraction(value, key):
    n = number(value, key)
    if n > D("1"):
        raise ValueError(f"{key} 不能超过 1")
    return n


def exact(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def rows(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 必须为非空数组")
    return value


def inspect_impression(item, floor, duration, alerts):
    ident = item["id"]
    end = number(item["end"], "end")
    points = []
    conflict = False
    for obs in rows(item["observations"], "observations"):
        fields(obs, "time visible foreground")
        t = number(obs["time"], "time")
        visible = fraction(obs["visible"], "visible")
        foreground = obs["foreground"]
        if type(foreground) is not bool:
            raise ValueError("foreground 必须为布尔值")
        if t >= end or (points and t < points[-1][0]):
            raise ValueError("time 须按非降序排列且严格小于 end")
        point = (t, visible, foreground)
        if points and t == points[-1][0]:
            differs = point != points[-1]
            conflict |= differs
            alerts.append(dict(id=ident, time=exact(t),
                               level="CRITICAL" if differs else "WARNING",
                               code="TIME_CONFLICT" if differs else "DUPLICATE_TIME"))
        else:
            points.append(point)

    if conflict:
        return dict(id=ident, spans=None, longest=None, longest_ms=None, passed=None)

    spans = []
    for i, (start, visible, foreground) in enumerate(points):
        stop = points[i + 1][0] if i + 1 < len(points) else end
        if foreground and visible >= floor:
            if spans and spans[-1][1] == start:
                spans[-1] = (spans[-1][0], stop)
            else:
                spans.append((start, stop))

    longest = max((b - a for a, b in spans), default=ZERO)
    passed = longest >= duration
    if not passed:
        alerts.append(dict(id=ident, time=None, level="CRITICAL", code="SHORT_RUN"))
    ms = (longest * D("1000")).quantize(D("1"), rounding=ROUND_HALF_UP)
    return dict(id=ident, spans=[[exact(a), exact(b)] for a, b in spans],
                longest=exact(longest), longest_ms=exact(ms), passed=passed)


def calculate(data):
    fields(data, "visible_floor duration_floor impressions")
    floor = fraction(data["visible_floor"], "visible_floor")
    duration = number(data["duration_floor"], "duration_floor")
    if not floor or not duration:
        raise ValueError("两项门槛均须大于 0")
    seen = set()
    results, alerts = [], []
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        for item in rows(data["impressions"], "impressions"):
            fields(item, "id end observations")
            ident = item["id"]
            if (not isinstance(ident, str) or not ident or ident != ident.strip()
                    or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                           or 0xd800 <= ord(c) <= 0xdfff for c in ident)):
                raise ValueError("id 须为非空文本，禁止首尾空白、控制符、行段分隔符和代理码")
            if ident in seen:
                raise ValueError("曝光 id 重复")
            seen.add(ident)
            results.append(inspect_impression(item, floor, duration, alerts))
    return dict(policy=POLICY, disclaimer=NOTICE, visible_floor=exact(floor),
                duration_floor=exact(duration), results=results, alerts=alerts)


def build_demo_data():
    return dict(visible_floor="0.5", duration_floor="1", impressions=[
        dict(id="A", end="1.2", observations=[
            dict(time=0, visible="0.5", foreground=True),
            dict(time="0.6", visible="0.8", foreground=True),
            dict(time="0.60", visible="0.80", foreground=True)]),
        dict(id="B", end="1.8", observations=[
            dict(time=0, visible=1, foreground=True),
            dict(time="0.7", visible=1, foreground=False),
            dict(time=1, visible=1, foreground=True)])])


def render_markdown(report):
    def escape(s):
        return re.sub(r"([!-\/:-@\[-`{-~])", r"\\\1", s)

    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"门槛（{report['policy']}）为可视比例 ≥ {report['visible_floor']}，"
             f"连续时长 ≥ {report['duration_floor']} 秒。", "",
             "|曝光|合格区间（秒）|最长（秒）|约合毫秒|判定|", "|---|---|---:|---:|---|"]
    for row in report["results"]:
        spans = "、".join(f"[{a}, {b})" for a, b in row["spans"] or [])
        status = {True: "达标", False: "未达标", None: "冲突待核"}[row["passed"]]
        intervals = spans or ("无" if row["spans"] is not None else "—")
        lines.append(f"|{escape(row['id'])}|{intervals}|{row['longest'] or '—'}|"
                     f"{row['longest_ms'] or '—'}|{status}|")
    lines.extend(["", "## 风险提示", ""])
    messages = {"SHORT_RUN": "最长连续时长不足", "TIME_CONFLICT": "同一时刻状态冲突",
                "DUPLICATE_TIME": "重复采样已合并"}
    for alert in report["alerts"]:
        when = "" if alert["time"] is None else f"（{alert['time']} 秒）"
        lines.append(f"- **{alert['level']}** {alert['code']}　{escape(alert['id'])}"
                     f"{when} {messages[alert['code']]}")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
