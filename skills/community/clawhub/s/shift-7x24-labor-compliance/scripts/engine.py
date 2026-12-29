#!/usr/bin/env python3
"""7×24 排班辅助审计。"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "7×24 运维值守与安保巡逻排班冲突检测、法定工时上限与换班最小间隔审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = ("仅为辅助工具，不构成最终审计或法律意见。仅统计输入期间，"
          "月加班为估算值，须复核完整考勤、适用工时制度及例外。")
ZERO = D(0)
HOUR = timedelta(hours=1)
LIMITS = {
    "min_rest_hours": ("11", "0", "168"),
    "max_streak": ("6", "1", "366"),
    "weekly_hours": ("40", "0.01", "168"),
    "monthly_overtime_hours": ("36", "0", "36"),
}


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"对象字段错误，必填 {required or '无'}")


def number(value, key, low, high, integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    if not re.fullmatch(r"-?[0-9]{1,6}(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError(f"{key} 需要普通十进制数，最多两位小数")
    n = D(value)
    if not D(low) <= n <= D(high) or (integer and n != n.to_integral_value()):
        raise ValueError(f"{key} 超出范围或不符合整数要求")
    return n or ZERO


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,32}", value):
        raise ValueError("标识符无效")
    return value


def timestamp(value, day=False):
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}" + ("" if day else r"T[0-9]{2}:[0-9]{2}")
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("日期或时间格式无效")
    return datetime.fromisoformat(value)


def validate(data):
    fields(data, "start_date end_date roles shifts", ("thresholds",))
    start = timestamp(data["start_date"], True)
    last = timestamp(data["end_date"], True)
    if last < start or D((last - start).days) >= D(366) or last.date() == date.max:
        raise ValueError("日期须正序、含首尾共 1 至 366 天且可计算次日")
    end = last + timedelta(days=1)
    params = data.get("thresholds", {})
    fields(params, "", LIMITS)
    limits = {k: number(params.get(k, default), k, low, high, k == "max_streak")
              for k, (default, low, high) in LIMITS.items()}
    roles = data["roles"]
    if not isinstance(roles, dict) or not 1 <= len(roles) <= 32:
        raise ValueError("roles 需要 1 至 32 个岗位")
    needs = {identifier(k): number(v, "岗位人数", 1, 10000, True) for k, v in roles.items()}
    shifts = data["shifts"]
    if not isinstance(shifts, list) or len(shifts) > 10000:
        raise ValueError("shifts 须为不超过 10000 项的数组")
    ids = set()
    staff = defaultdict(list)
    for row in shifts:
        fields(row, "id staff role start end")
        sid, person, role = (identifier(row[k]) for k in ("id", "staff", "role"))
        if sid in ids or role not in needs:
            raise ValueError("班次编号重复或岗位未定义")
        ids.add(sid)
        a, b = timestamp(row["start"]), timestamp(row["end"])
        if not start <= a < b <= end or b - a > timedelta(days=1):
            raise ValueError("班次须在审计期内、结束晚于开始且不超过 24 小时")
        staff[person].append((a, b, sid, role))
    return start, end, limits, needs, staff


def stamp(t):
    return t.isoformat(timespec="minutes")


def minutes(a, b):
    delta = b - a
    return D(delta.days) * 1440 + D(delta.seconds) / 60


def hours(m):
    return format((m / 60).quantize(D("0.0001"), rounding=ROUND_HALF_UP), "f")


def employee(person, rows, limits, changes, alerts):
    # 最晚结束的班次代表当前连续占用区间，嵌套班次不能产生虚假休息。
    previous = None
    events = defaultdict(list)
    for a, b, sid, role in sorted(rows):
        if previous:
            finish, other = previous
            if a < finish:
                alerts.append(dict(level="CRITICAL", code="OVERLAP", staff=person,
                                   previous_id=other, shift_id=sid, start=stamp(a),
                                   end=stamp(min(b, finish))))
            elif minutes(finish, a) < limits["min_rest_hours"] * 60:
                alerts.append(dict(level="CRITICAL", code="REST", staff=person,
                                   previous_id=other, shift_id=sid, gap_hours=hours(minutes(finish, a))))
        if not previous or b > previous[0]:
            previous = b, sid
        events[a].append((role, D(1)))
        events[b].append((role, D(-1)))

    # 每人每段仅计一次工时。跨岗重叠时无法确认实际岗位。
    active = Counter()
    daily = defaultdict(D)
    points = sorted(events)
    for a, b in zip(points, points[1:]):
        for role, change in events[a]:
            active[role] += change
            if not active[role]:
                del active[role]
        if not active:
            continue
        if len(active) == 1:
            role = next(iter(active))
            changes[role][a] += D(1)
            changes[role][b] -= D(1)
        while a < b:
            midnight = datetime.combine(a.date() + timedelta(days=1), datetime.min.time())
            daily[a.date()] += minutes(a, min(midnight, b))
            a = midnight

    weekly, monthly = defaultdict(D), defaultdict(D)
    prior = None
    streak = longest = ZERO
    regular = ZERO
    for day, worked in sorted(daily.items()):
        streak = streak + 1 if prior and (day - prior).days == 1 else D(1)
        longest = max(longest, streak)
        if streak == limits["max_streak"] + 1:
            alerts.append(dict(level="CRITICAL", code="STREAK", staff=person, date=day.isoformat()))
        prior = day
        week = (day - timedelta(days=day.weekday())).isoformat()
        if week not in weekly:
            regular = ZERO
        weekly[week] += worked
        normal = min(worked, D(8) * 60, limits["weekly_hours"] * 60 - regular)
        regular += normal
        monthly[day.isoformat()[:7]] += worked - normal
    for period, total in weekly.items():
        if total > limits["weekly_hours"] * 60:
            alerts.append(dict(level="WARN", code="WEEKLY", staff=person, week=period,
                               hours=hours(total)))
    for period, total in monthly.items():
        if total > limits["monthly_overtime_hours"] * 60:
            alerts.append(dict(level="CRITICAL", code="MONTHLY", staff=person, month=period,
                               overtime_hours=hours(total)))
    return dict(staff=person, longest_streak=int(longest),
                weekly_hours={k: hours(v) for k, v in weekly.items()},
                monthly_overtime_hours={k: hours(v) for k, v in monthly.items()})


def coverage(start, end, role, need, changes, alerts):
    count = ZERO
    slot = start
    points = sorted(set(changes) | {end})
    index = 0
    while slot < end:
        stop = slot + HOUR
        cursor = slot
        minimum = None
        first_gap = None
        while cursor < stop:
            count += changes.get(cursor, ZERO)
            if points[index] == cursor:
                index += 1
            minimum = count if minimum is None else min(minimum, count)
            if count < need and first_gap is None:
                first_gap = cursor
            cursor = min(stop, points[index])
        if first_gap is not None:
            alerts.append(dict(level="CRITICAL", code="COVERAGE", role=role, slot=stamp(slot),
                               first_gap=stamp(first_gap), minimum=int(minimum), required=int(need)))
        slot = stop


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        start, end, limits, needs, staff = validate(data)
        changes = {k: defaultdict(D) for k in needs}
        alerts = []
        employees = [employee(p, staff[p], limits, changes, alerts) for p in sorted(staff)]
        for role in sorted(needs):
            coverage(start, end, role, needs[role], changes[role], alerts)
        return dict(skill_id="55_shift_7x24_labor_compliance", policy=POLICY, disclaimer=NOTICE,
                    start_date=data["start_date"], end_date=data["end_date"],
                    thresholds={k: format(v, "f") for k, v in limits.items()},
                    daily_regular_hours="8", roles={k: int(needs[k]) for k in sorted(needs)},
                    slots_per_role=int(minutes(start, end) / 60), employees=employees, alerts=alerts)


def build_demo_data():
    day = "2026-06-01"
    rows = [("A", "00:00", "08:00"), ("B", "08:00", "16:00"),
            ("A", "15:30", "20:00"), ("A", "19:30", "23:30")]
    return dict(start_date=day, end_date=day, roles={"NOC": 1},
                shifts=[dict(id=f"S{i}", staff=p, role="NOC", start=day+"T"+a, end=day+"T"+b)
                        for i, (p, a, b) in enumerate(rows)])


def render_markdown(r):
    t = r["thresholds"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 参数（{r['policy']}）", "",
             f"{r['start_date']} 至 {r['end_date']}，每岗核验 {r['slots_per_role']} 个小时段。",
             "最低人数：" + "，".join(f"{k} {v} 人" for k, v in r["roles"].items()),
             f"最短休息 {t['min_rest_hours']} 小时，最长连勤 {t['max_streak']} 天，"
             f"日标准 {r['daily_regular_hours']} 小时，周标准 {t['weekly_hours']} 小时，"
             f"月加班上限 {t['monthly_overtime_hours']} 小时。", "", "## 风险提示", ""]
    labels = dict(COVERAGE="缺岗", OVERLAP="班次重叠", REST="休息不足",
                  STREAK="连勤超限", WEEKLY="周工时超标", MONTHLY="月加班超限")
    for a in r["alerts"]:
        detail = "，".join(f"{k}={v}" for k, v in a.items() if k not in ("level", "code"))
        lines.append(f"- **{a['level']}** {labels[a['code']]} {a['code']}　{detail}")
    if not r["alerts"]:
        lines.append("未发现预警。")
    lines += ["", "## 员工工时", "", "|员工|最长连勤天数|周一及周工时|月份及估算加班小时|",
              "|---|---:|---|---|"]
    for e in r["employees"]:
        week, month = ("，".join(f"{k} {v}" for k, v in e[field].items())
                       for field in ("weekly_hours", "monthly_overtime_hours"))
        lines.append(f"|{e['staff']}|{e['longest_streak']}|{week}|{month}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,6}(?:\.[0-9]{1,2})?", token):
        raise ValueError("JSON 数值格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_int=literal, parse_float=literal, parse_constant=literal)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
