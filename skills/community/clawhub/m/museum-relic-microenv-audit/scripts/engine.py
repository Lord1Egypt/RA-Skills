#!/usr/bin/env python3
"""单测点、单材质、单自然年的预防性保护辅助核查。"""
import argparse
import calendar
import json
import re
import sys
from collections import deque
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "博物馆/档案馆藏品微环境温湿度波动稳定度、年累积光照曝光量与除酸防霉达标审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供预防性保护辅助质控，不构成文物主管部门检查或最终审计结论。仅覆盖所报记录，不推定全年完整或实际除酸效果。"
# 拟议 / PENDING_POLICY_PARAM，依次为温湿度上下界、滚动极差、照度、年曝光量
BANDS = {
    "paper":    (16, 22, 45, 55, 2, 5, 50, 50000),
    "textiles": (16, 22, 45, 55, 2, 5, 50, 50000),
    "lacquer":  (18, 24, 50, 60, 2, 5, 100, 150000),
    "wood":     (16, 24, 45, 60, 2, 5, 150, 300000),
    "metal":    (15, 25, 15, 40, 4, 5, 300, 600000),
    "stone":    (10, 28, 30, 65, 5, 10, 300, 600000),
}
KEYS = "temp_min temp_max rh_min rh_max temp_swing rh_swing lux annual_lux_h".split()
AIR = ("so2", "no2", "o3", "formaldehyde")
COMMON = dict(uv=75, mold_rh=65, mold_hours=24, gap_minutes=60,
              so2=10, no2=20, o3=10, formaldehyde=50)
ZERO = D(0)


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def number(v, key, low=0, high=1000000000):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,6})?", str(v)):
        raise ValueError(f"{key} 数字格式或精度无效")
    n = D(v)
    if not D(low) <= n <= D(high):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def limits(material, overrides):
    defaults = dict(zip(KEYS, BANDS[material]), **COMMON)
    fields(overrides, "", " ".join(defaults))
    p = {}
    for key, default in defaults.items():
        low, high = 0, 1000000000
        if key in ("temp_min", "temp_max"):
            low, high = -100, 100
        elif key == "temp_swing":
            high = 200
        elif key.startswith("rh_") or key == "mold_rh":
            high = 100
        elif key == "gap_minutes":
            high = 1440
        elif key == "mold_hours":
            high = 8784
        p[key] = number(overrides.get(key, default), key, low, high)
    if p["temp_min"] > p["temp_max"] or p["rh_min"] > p["rh_max"]:
        raise ValueError("温湿度上下界倒置")
    if not p["gap_minutes"] or not p["mold_hours"]:
        raise ValueError("断档和持续时长阈值必须为正")
    return p


def rows(data, key, required, optional=""):
    items = data[key]
    if not isinstance(items, list) or not 1 <= len(items) <= 100000:
        raise ValueError(f"{key} 需要 1 至 100000 条记录")
    seen = set()
    for row in items:
        fields(row, "id " + required, optional)
        uid = row["id"]
        if not isinstance(uid, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", uid):
            raise ValueError(f"{key} 编号格式无效")
        if uid in seen:
            raise ValueError(f"{key} 编号重复")
        seen.add(uid)
        yield row


def minutes(start, end):
    delta = end - start
    return D(delta.days) * 1440 + D(delta.seconds) / 60


class Swing:
    """两个单调队列保留闭区间内的极值和来源。"""
    def __init__(self):
        self.low = deque()
        self.high = deque()

    def push(self, t, value, uid):
        for q in (self.low, self.high):
            while q and minutes(q[0][0], t) > 1440:
                q.popleft()
        while self.low and self.low[-1][1] >= value:
            self.low.pop()
        while self.high and self.high[-1][1] <= value:
            self.high.pop()
        self.low.append((t, value, uid))
        self.high.append((t, value, uid))
        return self.high[0][1] - self.low[0][1], self.low[0][2], self.high[0][2]


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "year material logs light", "limits calibrated deacidified")
    year, material = data["year"], data["material"]
    if type(year) is not int or not 1000 <= year <= 9999:
        raise ValueError("year 应为四位整数")
    if not isinstance(material, str) or material not in BANDS:
        raise ValueError("材质无效")
    p = limits(material, data.get("limits", {}))
    alerts = []

    def alert(code, ref, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, ref=ref, message=message))

    for key in ("calibrated", "deacidified"):
        if key in data and type(data[key]) is not bool:
            raise ValueError(f"{key} 必须为布尔值")
    if not data.get("calibrated"):
        alert("CALIBRATION", "-", "缺少有效校准确认", "WARNING")
    if material == "paper" and not data.get("deacidified"):
        alert("DEACIDIFICATION", "-", "请复核纸质藏品除酸需求与记录", "WARNING")

    previous = wet_start = None
    previous_id = wet_id = None
    longest = ZERO
    swings = {"temp": Swing(), "rh": Swing()}
    peaks = dict.fromkeys(swings, ZERO)
    for row in rows(data, "logs", "at temp rh", " ".join(AIR)):
        uid, stamp = row["id"], row["at"]
        if not isinstance(stamp, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", stamp):
            raise ValueError("at 时间格式无效")
        t = datetime.fromisoformat(stamp)
        if t.year != year or (previous and t <= previous):
            raise ValueError("日志需在指定年内严格递增")
        if previous:
            gap = minutes(previous, t)
            if gap > p["gap_minutes"]:
                alert("LOG_GAP", uid, f"距 {previous_id} 间隔 {plain(gap)} 分钟", "WARNING")
                wet_start = None
        previous, previous_id = t, uid
        rh = number(row["rh"], "rh", 0, 100)
        for key, value, unit in (("temp", number(row["temp"], "temp", -100, 100), "℃"),
                                 ("rh", rh, "%RH")):
            lo, hi = p[key + "_min"], p[key + "_max"]
            if not lo <= value <= hi:
                alert(key.upper() + "_BAND", uid,
                      f"{plain(value)} {unit} 超出 {plain(lo)} 至 {plain(hi)}", "WARNING")
            span, a, b = swings[key].push(t, value, uid)
            peaks[key] = max(peaks[key], span)
            cap = p[key + "_swing"]
            if span > cap:
                alert(key.upper() + "_SWING", uid,
                      f"24小时极差 {plain(span)} {unit} 超过 {plain(cap)}，低点 {a}、高点 {b}，机械应力风险")
        if rh > p["mold_rh"]:
            if wet_start is None:
                wet_start, wet_id, flagged = t, uid, False
            duration = minutes(wet_start, t)
            longest = max(longest, duration)
            if not flagged and duration >= p["mold_hours"] * 60:
                alert("MOLD", uid, f"自 {wet_id} 连续高湿 {plain(duration)} 分钟，霉变风险")
                flagged = True
        else:
            wet_start = None
        missing = [k for k in AIR if k not in row]
        if missing:
            alert("AIR_MISSING", uid, "缺测 " + "、".join(missing), "WARNING")
        for k in AIR:
            if k in row:
                value = number(row[k], k)
                if value > p[k]:
                    alert(k.upper(), uid, f"{plain(value)} µg/m³ 超过 {plain(p[k])}")

    hours = exposure = ZERO
    for row in rows(data, "light", "hours lux uv"):
        h = number(row["hours"], "hours", 0, 8784)
        hours += h
        if not h or hours > D(8784 if calendar.isleap(year) else 8760):
            raise ValueError("时长必须为正且合计不能超过自然年")
        lux = number(row["lux"], "lux")
        uv = number(row["uv"], "uv")
        exposure += lux * h
        for k, value, unit in (("lux", lux, "lx"), ("uv", uv, "µW/lm")):
            if value > p[k]:
                alert(k.upper(), row["id"], f"{plain(value)} {unit} 超过 {plain(p[k])}")
    if exposure > p["annual_lux_h"]:
        alert("ANNUAL_LIGHT", "-", f"{plain(exposure)} lx·h 超过年限值 {plain(p['annual_lux_h'])}")
    status = "WARNING" if alerts else "OK"
    if any(a["level"] == "CRITICAL" for a in alerts):
        status = "CRITICAL"
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, year=year, material=material,
                limits={k: plain(v) for k, v in p.items()}, status=status,
                max_temp_swing=plain(peaks["temp"]), max_rh_swing=plain(peaks["rh"]),
                longest_high_rh_minutes=plain(longest), display_hours=plain(hours),
                annual_lux_h=plain(exposure), alerts=alerts)


def build_demo_data():
    return dict(year=2025, material="paper", deacidified=True,
                logs=[dict(id="A", at="2025-06-01T08:00", temp=20, rh=50, **dict.fromkeys(AIR, 2)),
                      dict(id="B", at="2025-06-01T10:00", temp=23, rh=68,
                           so2=12, no2=8, o3=5, formaldehyde=10)],
                light=[dict(id="L1", hours=1000, lux=45, uv=50),
                       dict(id="L2", hours=100, lux=60, uv=80)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"## {r['year']} 年 · {r['material']} · {r['status']}",
             "", f"- 24 小时最大极差　{r['max_temp_swing']} ℃，{r['max_rh_swing']} 个湿度百分点",
             f"- 最长连续高湿　{r['longest_high_rh_minutes']} 分钟",
             f"- 展示 {r['display_hours']} 小时，年累计曝光 {r['annual_lux_h']} lx·h",
             "", f"## 有效阈值（{POLICY}）", "",
             "，".join(f"\x60{k}\x60 = {v}" for k, v in r["limits"].items()),
             "", "## 风险提示", "", "|级别|规则|记录|说明|", "|---|---|---|---|"]
    for a in r["alerts"]:
        lines.append("|{level}|\x60{code}\x60|\x60{ref}\x60|{message}|".format(**a))
    if not r["alerts"]:
        lines.append("|OK|-|-|所报记录无预警|")
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def reject(token):
    raise ValueError("数字格式无效")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path)
    source.add_argument("--demo", action="store_true")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_constant=reject, parse_float=lambda s: reject(s) if "e" in s.lower() else D(s))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
