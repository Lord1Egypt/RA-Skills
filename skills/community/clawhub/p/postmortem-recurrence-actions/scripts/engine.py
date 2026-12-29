#!/usr/bin/env python3
"""事故复发与整改逾期追踪。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "事故复发与整改逾期追踪"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助工具，须经专业复核，不构成最终审计结论。"
ZERO = D("0")
HOUR = D("3600")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\-一-鿿]{1,64}", value):
        raise ValueError("标识须为 1 至 64 位汉字、英文字母、数字、下划线或短横线")
    return value


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("窗口须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError("仅支持普通十进制，整数至多18位，小数至多6位")
    n = D(value)
    if n < ZERO:
        raise ValueError("窗口不能为负")
    return n or ZERO


def stamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC YYYY-MM-DDTHH:MM:SSZ")
    return datetime.fromisoformat(value[:-1])


def seconds(start, end):
    delta = end - start
    return D(delta.days) * D("86400") + D(delta.seconds)


def minutes(duration):
    return format((duration / D("60")).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def lifecycle(events, cutoff):
    if not isinstance(events, list) or not events:
        raise ValueError("events 须为非空数组")
    times = {}
    previous = None
    for event in events:
        fields(event, "type at")
        kind = event["type"]
        allowed = ("START",) if not times else ("ACK", "RESTORE")
        if kind not in allowed or kind in times or "RESTORE" in times:
            raise ValueError("事件顺序须为 START、可选 ACK、可选 RESTORE")
        at = stamp(event["at"])
        if at > cutoff or (previous is not None and at < previous):
            raise ValueError("事件时间倒序或晚于快照")
        times[kind] = previous = at
    return times["START"], times.get("ACK"), times.get("RESTORE")


def read_incidents(rows, cutoff):
    incidents = {}
    for row in rows:
        fields(row, "id confirmed_cause events")
        key = identifier(row["id"])
        if key in incidents:
            raise ValueError("事故 ID 重复")
        cause = row["confirmed_cause"]
        if cause is not None:
            identifier(cause)
        incidents[key] = (cause, *lifecycle(row["events"], cutoff))
    return incidents


def review(incidents, window, alerts):
    results, groups, history = [], [], {}
    for key in sorted(incidents, key=lambda k: (incidents[k][1], k)):
        cause, start, ack, end = incidents[key]
        results.append(dict(id=key, confirmed_cause=cause, status="RESTORED" if end else "OPEN",
                            ack_minutes=minutes(seconds(start, ack)) if ack else None,
                            restore_minutes=minutes(seconds(start, end)) if end else None))
        if not end:
            alerts.append(dict(level="WARNING", code="OPEN", id=key))
        if not ack:
            alerts.append(dict(level="WARNING", code="NO_ACK", id=key))
        if cause is None:
            continue
        previous = history.get(cause)
        if previous is None or seconds(previous[0], start) > window:
            group = dict(confirmed_cause=cause, incident_ids=[])
            groups.append(group)
        else:
            group = previous[1]
            alerts.append(dict(level="WARNING", code="RECURRENCE", id=key))
        group["incident_ids"].append(key)
        history[cause] = start, group
    return results, [g for g in groups if len(g["incident_ids"]) > 1]


def impact(timeline, due):
    closed, ongoing = [], []
    total, right = ZERO, due
    for start, key, end in timeline:
        if start <= due:
            continue
        if end is None:
            ongoing.append(key)
        else:
            closed.append(key)
            # Merge overlapping restored intervals without counting open time.
            if end > right:
                total += seconds(max(right, start), end)
                right = end
    return total, closed, ongoing


def rank_actions(rows, incidents, cutoff, alerts):
    timelines = {}
    for key, (cause, start, _, end) in incidents.items():
        if cause is not None:
            timelines.setdefault(cause, []).append((start, key, end))
    for timeline in timelines.values():
        timeline.sort()
    seen, ranked = set(), []
    for row in rows:
        fields(row, "id incident_id due_at", "completed_at")
        key, source = identifier(row["id"]), identifier(row["incident_id"])
        if key in seen or key in incidents or source not in incidents:
            raise ValueError("整改 ID 重复、与事故 ID 冲突或关联事故不存在")
        seen.add(key)
        cause, start, _, _ = incidents[source]
        due = stamp(row["due_at"])
        done = stamp(row["completed_at"]) if "completed_at" in row else None
        if due < start or (done and not start <= done <= cutoff):
            raise ValueError("整改时间早于起报或完成时间晚于快照")
        if done or due >= cutoff:
            continue
        total, closed, ongoing = impact(timelines.get(cause, ()), due)
        item = dict(id=key, incident_id=source, due_at=row["due_at"],
                    overdue_minutes=minutes(seconds(due, cutoff)),
                    downtime_minutes=minutes(total) if cause is not None else None,
                    restored_ids=closed, open_ids=ongoing)
        ranked.append((cause is None, -total, due, key, item))
    result = []
    for *_, item in sorted(ranked):
        result.append(item)
        alerts.append(dict(level="CRITICAL", code="OVERDUE", id=item["id"]))
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of incidents actions", "window_hours")
        cutoff = stamp(data["as_of"])
        window = number(data.get("window_hours", "720"))
        if not isinstance(data["incidents"], list) or not data["incidents"]:
            raise ValueError("incidents 须为非空数组")
        if not isinstance(data["actions"], list):
            raise ValueError("actions 须为数组")
        incidents = read_incidents(data["incidents"], cutoff)
        alerts = []
        rows, groups = review(incidents, window * HOUR, alerts)
        overdue = rank_actions(data["actions"], incidents, cutoff, alerts)
        return dict(policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"],
                    window_hours=format(window.normalize(), "f"), incidents=rows,
                    recurrence_groups=groups, overdue_actions=overdue, alerts=alerts)


def build_demo_data():
    def incident(key, cause, *times):
        return dict(id=key, confirmed_cause=cause, events=[
            dict(type=kind, at="2026-01-01T" + time + "Z")
            for kind, time in zip(("START", "ACK", "RESTORE"), times)])

    return dict(as_of="2026-01-01T12:00:00Z", window_hours="24",
                incidents=[incident("I1", "队列", "08:00:00", "08:01:00", "08:20:00"),
                           incident("I2", "队列", "10:00:00", "10:02:00", "10:30:00"),
                           incident("I3", "队列", "11:00:00"),
                           incident("I4", "缓存", "09:00:00", "09:01:00", "09:05:00")],
                actions=[dict(id="A1", incident_id="I1", due_at="2026-01-01T09:00:00Z"),
                         dict(id="A2", incident_id="I4", due_at="2026-01-01T11:00:00Z",
                              completed_at="2026-01-01T10:00:00Z")])


def render_markdown(r):
    def show(value):
        return "—" if value is None else str(value).replace("_", r"\_")

    def table(header, rows):
        lines.extend(["", "|" + "|".join(header) + "|", "|"+ "---|" * len(header)])
        lines.extend("|" + "|".join(map(show, row)) + "|" for row in rows)

    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"快照 {r['as_of']}，复发窗口 {r['window_hours']} 小时。规则与阈值均为{r['policy']}。",
             "", "## 事故明细（分钟）"]
    table(["事故", "确认根因", "状态", "响应", "恢复"],
          ([i["id"], i["confirmed_cause"], "未恢复" if i["status"] == "OPEN" else "已恢复",
            i["ack_minutes"], i["restore_minutes"]] for i in r["incidents"]))
    lines += ["", "## 同因复发", ""]
    for g in r["recurrence_groups"]:
        lines.append(f"- {show(g['confirmed_cause'])}　{show(' → '.join(g['incident_ids']))}")
    if not r["recurrence_groups"]:
        lines.append("无复发组。")
    lines += ["", "## 逾期整改排名（分钟）", "",
              "到期后新发同因事故仅合并已恢复区间，未恢复另列。根因未确认时停机量未知。"]
    table(["整改", "来源", "到期", "逾期", "停机", "已恢复", "未恢复"],
          ([a["id"], a["incident_id"], a["due_at"], a["overdue_minutes"], a["downtime_minutes"],
            "、".join(a["restored_ids"]) or "—", "、".join(a["open_ids"]) or "—"]
           for a in r["overdue_actions"]))
    lines += ["", "## 风险提示", ""]
    labels = dict(OPEN="未恢复", NO_ACK="缺少响应记录", RECURRENCE="同因复发", OVERDUE="整改逾期")
    lines.extend(f"- **{a['level']}** {show(a['id'])}　{labels[a['code']]}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
