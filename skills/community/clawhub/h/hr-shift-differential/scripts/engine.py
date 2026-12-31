#!/usr/bin/env python3
"""跨夜班次津贴时段拆算。"""
import argparse
import heapq
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨夜班次津贴时段拆算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作津贴拆算辅助工具，不构成最终审计或发薪依据。"
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", token):
        raise ValueError("须用普通十进制，整数最多18位，小数最多12位")
    n = D(token)
    if n < ZERO:
        raise ValueError("数值不可为负")
    return n if n else ZERO


def minute(value):
    n = number(value)
    if n != n.to_integral_value():
        raise ValueError("分钟必须为整数")
    return n.to_integral_value()


def plain(n):
    return format(n.normalize(), "f")


def fields(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != set(expected.split()):
        raise ValueError(f"对象字段应为 {expected}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    # Keep decimal tokens intact until field validation (including tiny fractions).
    def token(s):
        number(s)
        return s

    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=number,
                      object_pairs_hook=unique_object)


def calculate(data):
    with localcontext() as ctx:
        # At most 18 minute digits, two 30-digit factors and 4 carry digits.
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "hourly_base shifts breaks windows")
    base = number(data["hourly_base"])
    if not base:
        raise ValueError("hourly_base 必须为正")
    alerts = []
    seen = set()
    spans = {}
    for kind in ("shifts", "breaks", "windows"):
        rows = data[kind]
        if not isinstance(rows, list) or len(rows) > 1000 or (kind == "shifts" and not rows):
            raise ValueError(f"{kind} 须为最多1000项的数组，班次不能为空")
        spans[kind] = []
        for row in rows:
            fields(row, "id start end rate" if kind == "windows" else "id start end")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", key):
                raise ValueError("id 须以英文字母开头，仅允许英文、数字、下划线和短横线，最长64位")
            if key in seen:
                raise ValueError(f"id 重复 {key}")
            seen.add(key)
            start, end = minute(row["start"]), minute(row["end"])
            rate = number(row["rate"]) if kind == "windows" else ZERO
            if start >= end:
                alerts.append(dict(level="CRITICAL", code="INVALID_SPAN",
                                   message=f"{key} 起点 {start} 不早于终点 {end}"))
            else:
                spans[kind].append((start, end, key, rate))

    shifts = sorted(spans["shifts"])
    blocked = set()
    latest = None
    for shift in shifts:
        if latest and shift[0] < latest[1]:
            blocked.update((latest[2], shift[2]))
            alerts.append(dict(level="CRITICAL", code="SHIFT_OVERLAP",
                               message=f"班次 {latest[2]} 与 {shift[2]} 重叠"))
        if latest is None or shift[1] > latest[1]:
            latest = shift

    report = dict(policy=POLICY, disclaimer=NOTICE, hourly_base=plain(base),
                  alerts=alerts, segments=[], paid_minutes=None, premium=None)
    # Invalid policy spans could affect all shifts.
    if any(a["code"] == "INVALID_SPAN" for a in alerts):
        return report

    # Sweep distinct endpoints. Expire windows lazily in descending rate order.
    points = set()
    changes = {}
    starts = {}
    for kind, rows in spans.items():
        for start, end, key, rate in rows:
            if key in blocked:
                continue
            points.update((start, end))
            if kind == "breaks":
                changes[start] = changes.get(start, ZERO) + D(1)
                changes[end] = changes.get(end, ZERO) - D(1)
            elif kind == "windows":
                starts.setdefault(start, []).append((-rate, end))
    active = []
    depth = paid = numerator = ZERO
    valid = iter(s for s in shifts if s[2] not in blocked)
    shift = next(valid, None)
    times = sorted(points)
    for left, right in zip(times, times[1:]):
        if shift and left >= shift[1]:
            shift = next(valid, None)
        if shift is None:
            break
        depth += changes.get(left, ZERO)
        for item in starts.get(left, ()):
            heapq.heappush(active, item)
        while active and active[0][1] <= left:
            heapq.heappop(active)
        if depth or left < shift[0]:
            continue
        rate = -active[0][0] if active else ZERO
        duration = right - left
        paid += duration
        numerator += duration * base * rate
        report["segments"].append(dict(shift_id=shift[2], start=int(left), end=int(right),
                                       minutes=int(duration), rate=plain(rate)))
    if not alerts:
        total = (numerator / D(60)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        report.update(paid_minutes=int(paid), premium=format(total, "f"))
    return report


def demo():
    return dict(hourly_base="36", shifts=[
        dict(id="S1", start=1320, end=1560), dict(id="S2", start=1800, end=1920),
        dict(id="S3", start=1890, end=2010)],
        breaks=[dict(id="B1", start=1430, end=1460)],
        windows=[dict(id="W1", start=1380, end=1560, rate="0.2"),
                 dict(id="W2", start=1440, end=1500, rate="0.5")])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"窗口与费率为{r['policy']}。",
             f"小时基数 {r['hourly_base']} 元。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 有薪时段", "", "|班次|起点|终点|分钟|加成比例|", "|---|---:|---:|---:|---:|"]
    for s in r["segments"]:
        lines.append("|{shift_id}|{start}|{end}|{minutes}|{rate}|".format(**s))
    lines += ["", "## 汇总", ""]
    lines.append("存在冲突，暂停汇总。仅展示可独立拆算的班次。" if r["alerts"] else
                 f"有薪 {r['paid_minutes']} 分钟，额外津贴 {r['premium']} 元。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = decode(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
