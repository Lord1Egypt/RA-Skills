#!/usr/bin/env python3
"""按教学节次审计跨校区课表。"""
import argparse
from collections import defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "高校/职教多度量（节次/天/周）智能排课、教师/教室/实验室三维冲突与利用率审计器"
POLICY = "所有阈值与判定口径均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排课复核辅助工具，不构成最终审计结论。"
AXES = {"teacher": "教师", "cohort": "班级", "room": "场地"}


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(data, key, minimum=1, maximum=10000):
    items = data[key]
    if not isinstance(items, list) or not minimum <= len(items) <= maximum:
        raise ValueError(f"{key} 需要 {minimum} 至 {maximum} 项")
    return items


def token(value, key):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError(f"{key} 需要脱敏代号")
    return value


def number(value, key, low=0, high=1000000, whole=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 类型错误")
    if not re.fullmatch(r"-?[0-9]{1,7}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 需要普通十进制数，最多六位小数")
    n = D(value)
    if not low <= n <= high or (whole and n != n.to_integral_value()):
        raise ValueError(f"{key} 超出范围或不是要求的整数")
    return n if n else D(0)


def index(value, key, high, low=1):
    return int(number(value, key, low, high, True))


def fmt(n):
    return format(n.normalize() if n else D(0), "f")


def pct(n, denominator):
    if not denominator:
        return None
    return format((D(n) * 100 / denominator).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def catalog(data, key, schema, optional=""):
    result = {}
    for item in rows(data, key):
        fields(item, "id " + schema, optional)
        code = token(item["id"], key)
        if code in result:
            raise ValueError(f"{key} 重复 ID {code}")
        result[code] = item
    return result


def reference(row, key, table):
    code = token(row[key], key)
    if code not in table:
        raise ValueError(f"{key} 未登记 {code}")
    return code


def expand(row, weeks, days, count):
    first = index(row["week_start"], "week_start", weeks)
    last = index(row["week_end"], "week_end", weeks, first)
    unit = row["unit"]
    if unit not in ("period", "day", "week"):
        raise ValueError("unit 无效")
    required = {"week": set(), "day": {"weekday"},
                "period": {"weekday", "period_start", "period_end"}}
    if row.keys() & required["period"] != required[unit]:
        raise ValueError("节次或星期字段与 unit 不匹配")
    weekdays = range(1, days + 1)
    if unit != "week":
        weekdays = (index(row["weekday"], "weekday", days),)
    start, end = 1, count
    if unit == "period":
        start = index(row["period_start"], "period_start", count)
        end = index(row["period_end"], "period_end", count, start)
    for week in range(first, last + 1):
        for day in weekdays:
            for period in range(start, end + 1):
                yield week, day, period


def calculate(data):
    with localcontext() as context:
        context.prec = 50
        context.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "weeks days periods hours_per_period min_gap_minutes rooms teachers courses sessions blackouts")
    weeks = index(data["weeks"], "weeks", 53)
    days = index(data["days"], "days", 7)
    hours = number(data["hours_per_period"], "hours_per_period", D("0.000001"), 24)
    gap = number(data["min_gap_minutes"], "min_gap_minutes", 0, 1440)
    periods = {}
    previous = 0
    for i, item in enumerate(rows(data, "periods", 1, 48), 1):
        fields(item, "start end")
        start = index(item["start"], "start", 1439, previous)
        end = index(item["end"], "end", 1440)
        if start >= end:
            raise ValueError("节次结束须晚于开始")
        periods[i] = D(start), D(end)
        previous = end

    rooms = catalog(data, "rooms", "campus type seats", "stations max_per_station")
    seats, limits = {}, {}
    for code, room in rooms.items():
        token(room["campus"], "campus")
        kind = token(room["type"], "type")
        seats[code] = number(room["seats"], "seats", 1, whole=True)
        equipment = {"stations", "max_per_station"} & room.keys()
        if kind == "general":
            if equipment:
                raise ValueError("普通教室不接受工位参数")
        else:
            if len(equipment) != 2:
                raise ValueError("实验室缺少工位参数")
            stations = number(room["stations"], "stations", 1, whole=True)
            limits[code] = stations * number(room["max_per_station"], "max_per_station", D("0.000001"))

    teachers = catalog(data, "teachers", "max_weekly_hours")
    maxima = {k: number(v["max_weekly_hours"], "max_weekly_hours") for k, v in teachers.items()}
    courses = catalog(data, "courses", "cohort enrolled_students required_hours", "lab_type")
    enrollment, targets, cohorts = {}, {}, set()
    for code, course in courses.items():
        cohorts.add(token(course["cohort"], "cohort"))
        enrollment[code] = number(course["enrolled_students"], "enrolled_students", 1, whole=True)
        targets[code] = number(course["required_hours"], "required_hours", D("0.000001"))
        if "lab_type" in course and token(course["lab_type"], "lab_type") == "general":
            raise ValueError("lab_type 仅用于实验室")

    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    time_keys = "unit week_start week_end"
    partial = "weekday period_start period_end"
    resources = dict(room=rooms, teacher=teachers, cohort=cohorts)
    blocked = set()
    closed = defaultdict(set)
    expanded = 0

    def slots(row):
        nonlocal expanded
        for slot in expand(row, weeks, days, len(periods)):
            expanded += 1
            if expanded > 200000:
                raise ValueError("展开总量超过 200000 节")
            yield slot

    for row in rows(data, "blackouts", 0):
        fields(row, "axis resource " + time_keys, partial)
        axis = token(row["axis"], "axis")
        if axis not in resources:
            raise ValueError("禁排维度无效")
        resource = reference(row, "resource", resources[axis])
        for slot in slots(row):
            blocked.add((axis, resource, slot))
            if axis == "room":
                closed[resource].add(slot)

    bookings = {}
    taught = defaultdict(set)
    loads = defaultdict(set)
    used = defaultdict(set)
    demand = defaultdict(D)
    travel = defaultdict(dict)
    seen = set()
    for row in rows(data, "sessions", 0):
        fields(row, "id course teacher room " + time_keys, partial)
        sid = token(row["id"], "sessions")
        if sid in seen:
            raise ValueError(f"sessions 重复 ID {sid}")
        seen.add(sid)
        cid = reference(row, "course", courses)
        teacher = reference(row, "teacher", teachers)
        rid = reference(row, "room", rooms)
        room, course = rooms[rid], courses[cid]
        size = enrollment[cid]
        if size > seats[rid]:
            alert("CAPACITY", f"{sid} 在 {rid} 报名 {fmt(size)} 人，座位仅 {fmt(seats[rid])}")
        if "lab_type" in course and course["lab_type"] != room["type"]:
            alert("LAB_TYPE", f"{sid} 需要 {course['lab_type']}，{rid} 为 {room['type']}")
        if rid in limits and size > limits[rid]:
            alert("STATION_LIMIT", f"{sid} 在 {rid} 有 {fmt(size)} 人，工位上限 {fmt(limits[rid])} 人")
        assigned = dict(teacher=teacher, cohort=course["cohort"], room=rid)
        for slot in slots(row):
            week, day, p = slot
            when = f"第{week}周 星期{day} 第{p}节"
            for axis, resource in assigned.items():
                key = axis, resource, slot
                label = AXES[axis] + resource
                if key in bookings:
                    alert(axis.upper() + "_CONFLICT", f"{when} {label} 重排 {bookings[key]} 与 {sid}")
                else:
                    bookings[key] = sid
                if key in blocked:
                    alert("BLACKOUT", f"{when} {label} 禁排，涉及 {sid}")
                if axis != "room":
                    travel[axis, resource, week, day, p][room["campus"]] = sid
            taught[cid].add(slot)
            loads[teacher, week].add(slot)
            if slot not in closed[rid]:
                used[rid].add(slot)
                demand[rid] += size

    # 每个相邻占用节次边界给出一对跨校区证据，避免重排下的笛卡尔积。
    last = {}
    for axis, resource, week, day, p in sorted(travel):
        key = axis, resource, week, day
        current = travel[(*key, p)]
        if key in last:
            prev, before = last[key]
            minutes = periods[p][0] - periods[prev][1]
            if minutes < gap:
                pair = next(((a, b) for a in before for b in current if a != b), None)
                if pair:
                    a, b = pair
                    alert("COMMUTE", f"第{week}周 星期{day} {AXES[axis]}{resource} "
                          f"第{prev}节 {before[a]}({a}) 至第{p}节 {current[b]}({b}) "
                          f"仅 {fmt(minutes)} 分钟，要求 {fmt(gap)} 分钟", "WARNING")
        last[key] = p, current

    weekly, credits, usage = [], [], []
    for (teacher, week), times in sorted(loads.items()):
        actual = hours * len(times)
        cap = maxima[teacher]
        weekly.append(dict(teacher=teacher, week=week, hours=fmt(actual), max_hours=fmt(cap)))
        if actual > cap:
            alert("WEEKLY_LOAD", f"{teacher} 第{week}周 {fmt(actual)} 学时超过 {fmt(cap)} 学时")
    for cid, target in targets.items():
        actual = hours * len(taught[cid])
        credits.append(dict(course=cid, scheduled_hours=fmt(actual), required_hours=fmt(target),
                            difference=fmt(actual - target)))
        if actual < target:
            alert("SHORTFALL", f"{cid} 缺 {fmt(target - actual)} 学时")
        elif actual > target:
            alert("SURPLUS", f"{cid} 多 {fmt(actual - target)} 学时", "WARNING")
    total = D(weeks) * days * len(periods)
    for rid, room in rooms.items():
        available = total - len(closed[rid])
        occupied = len(used[rid])
        usage.append(dict(room=rid, type=room["type"], available_slots=int(available),
                          used_slots=occupied, time_pct=pct(occupied, available),
                          seat_pct=pct(demand[rid], seats[rid] * occupied)))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                weekly=weekly, credits=credits, utilization=usage)


def render_markdown(report):
    lines = ["# " + TITLE, "", POLICY + "。", NOTICE, "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    for key, heading, columns in (
        ("weekly", "教师周负荷", "教师|周|学时|上限"),
        ("credits", "大纲核对", "课程|已排学时|要求学时|差额"),
        ("utilization", "场地利用率", "场地|类型|开放节数|已用节数|时间利用率 %|座位占用率 %"),
    ):
        lines.extend(["", "## " + heading, "", "|" + columns + "|",
                      "|---" * len(columns.split("|")) + "|"])
        for row in report[key]:
            lines.append("|" + "|".join("—" if v is None else str(v) for v in row.values()) + "|")
    return "\n".join(lines)


def demo():
    return dict(
        weeks=2, days=5, hours_per_period=1, min_gap_minutes=30,
        periods=[dict(start=480, end=525), dict(start=535, end=580)],
        rooms=[dict(id="R", campus="A", type="general", seats=40),
               dict(id="L", campus="B", type="cnc", seats=24, stations=10, max_per_station=2)],
        teachers=[dict(id="T", max_weekly_hours=8), dict(id="U", max_weekly_hours=10)],
        courses=[dict(id="Theory", cohort="G", enrolled_students=28, required_hours=2),
                 dict(id="Practice", cohort="G", enrolled_students=26, required_hours=14, lab_type="cnc"),
                 dict(id="Lab", cohort="H", enrolled_students=16, required_hours=2, lab_type="chem")],
        sessions=[
            dict(id="S", course="Theory", teacher="T", room="R", unit="period",
                 week_start=1, week_end=2, weekday=1, period_start=1, period_end=1),
            dict(id="W", course="Practice", teacher="T", room="L", unit="week", week_start=2, week_end=2),
            dict(id="D", course="Lab", teacher="U", room="L", unit="day", week_start=2, week_end=2, weekday=1),
            dict(id="P", course="Practice", teacher="T", room="L", unit="period",
                 week_start=1, week_end=1, weekday=1, period_start=2, period_end=2)],
        blackouts=[dict(axis="room", resource="L", unit="day", week_start=2, week_end=2, weekday=5)])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_literal(raw):
    if "e" in raw.lower() or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数或非有限数")
    return number(raw, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_float=decimal_literal, parse_int=decimal_literal, parse_constant=decimal_literal)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
