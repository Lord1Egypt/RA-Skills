#!/usr/bin/env python3
"""12345 热线已回访工单时效与测评对账。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "12345 政务热线工单签收/办结/回访超时计算、退单率红线与测评扣分根因对账器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助对账，不构成最终审计结论或责任认定。"
ZERO, FULL = D("0"), D("100")
TIMES = ("received_at", "accepted_at", "resolved_at", "callback_at")
STAGES = ("accept_latency", "resolve_duration", "callback_latency")
CAPS = {
    "urgent": dict(zip(STAGES, ("300", "7200", "1800"))),
    "normal": dict(zip(STAGES, ("1800", "86400", "7200"))),
    "complex": dict(zip(STAGES, ("3600", "259200", "14400"))),
}
POINTS = dict(accept_latency="1", resolve_duration="2", callback_latency="1",
              bounced="2", repeated="3", dissatisfied="2", bounce_redline="1")
LABELS = dict(zip(POINTS, ("签收超时", "办结超时", "回访超时", "退单", "重办", "不满意", "退单越线加扣")))
RATES = dict(on_time_accept_rate="按时签收率", on_time_resolve_rate="按时办结率",
             bounce_back_rate="退单率", repeat_complaint_rate="重办率",
             citizen_satisfaction_rate="满意率")
FLAGS = ("bounced", "repeated", "satisfied")


def fields(obj, required, optional=()):
    if (not isinstance(obj, dict) or not set(required) <= obj.keys()
            or obj.keys() - set(required) - set(optional)):
        raise ValueError(f"字段缺失或多余，必填 {','.join(required) or '无'}，可选 {','.join(optional) or '无'}")


def numeric(value, key, seconds=False):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError(f"{key} 必须为十进制数")
    pattern = r"-?[0-9]{1,8}" if seconds else r"-?[0-9]{1,3}(?:\.[0-9]{1,2})?"
    if not re.fullmatch(pattern, str(value)):
        raise ValueError(f"{key} 数值格式错误")
    n = D(value)
    if seconds and not ZERO < n <= D("99999999"):
        raise ValueError(f"{key} 必须为正整数秒")
    if not seconds and not ZERO <= n <= FULL:
        raise ValueError(f"{key} 超出 0 至 100")
    return n if n else ZERO


def policy(obj):
    fields(obj, (), ("caps", "points", "bounce_limit_pct"))
    caps, points = obj.get("caps", {}), obj.get("points", {})
    fields(caps, (), CAPS)
    fields(points, (), POINTS)
    limits = {}
    for priority, defaults in CAPS.items():
        override = caps.get(priority, {})
        fields(override, (), STAGES)
        limits[priority] = {k: numeric(override.get(k, v), k, True) for k, v in defaults.items()}
    return dict(caps=limits, points={k: numeric(points.get(k, v), k) for k, v in POINTS.items()},
                bounce_limit_pct=numeric(obj.get("bounce_limit_pct", "5"), "bounce_limit_pct"))


def timestamp(value, key):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", value):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError(f"{key} 时间无效")


def durations(row, seen):
    fields(row, ("id", "department", "priority", *TIMES, *FLAGS))
    for key in ("id", "department"):
        if not isinstance(row[key], str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,40}", row[key]):
            raise ValueError(f"{key} 标识无效")
    if row["id"] in seen:
        raise ValueError("工单 id 重复")
    seen.add(row["id"])
    if row["priority"] not in tuple(CAPS) or any(type(row[k]) is not bool for k in FLAGS):
        raise ValueError("优先级或布尔标记无效")
    times = [timestamp(row[k], k) for k in TIMES]
    result = {}
    for stage, start, end in zip(STAGES, times, times[1:]):
        if end < start:
            raise ValueError(f"{stage} 时间倒序")
        delta = end - start
        result[stage] = D(delta.days) * D("86400") + D(delta.seconds)
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("tickets",), ("policy",))
    rows = data["tickets"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("tickets 需为 1 至 100000 条工单")
    rules = policy(data.get("policy", {}))
    seen = set()
    tickets = []
    hits = dict.fromkeys(RATES, ZERO)
    for index, row in enumerate(rows, 1):
        try:
            elapsed = durations(row, seen)
        except ValueError as exc:
            raise ValueError(f"第 {index} 条工单，{exc}") from exc
        caps = rules["caps"][row["priority"]]
        causes = [k for k in STAGES if elapsed[k] > caps[k]]
        if "accept_latency" not in causes:
            hits["on_time_accept_rate"] += D(1)
        if "resolve_duration" not in causes:
            hits["on_time_resolve_rate"] += D(1)
        for flag, metric in zip(FLAGS, ("bounce_back_rate", "repeat_complaint_rate", "citizen_satisfaction_rate")):
            if row[flag]:
                hits[metric] += D(1)
        causes.extend(k for k in ("bounced", "repeated") if row[k])
        if not row["satisfied"]:
            causes.append("dissatisfied")
        tickets.append(dict(id=row["id"], department=row["department"], priority=row["priority"],
                            **elapsed, causes=causes))

    count = D(len(rows))
    rates = {k: (v * FULL / count).quantize(D("0.01"), rounding=ROUND_HALF_UP)
             for k, v in hits.items()}
    # 在舍入前用交叉乘积判定全批次红线。
    redline = hits["bounce_back_rate"] * FULL > rules["bounce_limit_pct"] * count
    alerts = []
    if redline:
        alerts.append(dict(level="CRITICAL", code="bounce_redline", ticket_id=None))
    departments = {}
    breakdown = {k: dict(count=ZERO, deduction=ZERO) for k in POINTS}
    total = ZERO
    for ticket in tickets:
        name = ticket["department"]
        if name not in departments:
            departments[name] = dict(department=name, count=ZERO, deduction=ZERO,
                                     causes=dict.fromkeys(POINTS, ZERO))
        dept = departments[name]
        dept["count"] += D(1)
        causes = ticket["causes"]
        if redline and "bounced" in causes:
            causes.append("bounce_redline")
        loss = ZERO
        for cause in causes:
            if cause in STAGES:
                level = "CRITICAL" if ticket["priority"] == "urgent" else "WARN"
                alerts.append(dict(level=level, code=cause, ticket_id=ticket["id"]))
            cost = rules["points"][cause]
            breakdown[cause]["count"] += D(1)
            breakdown[cause]["deduction"] += cost
            dept["causes"][cause] += D(1)
            loss += cost
        ticket["deduction"] = loss
        dept["deduction"] += loss
        total += loss
    ranking = sorted(departments.values(), key=lambda d: (-d["deduction"], d["department"]))
    return dict(title=TITLE, policy_status=TAG, disclaimer=NOTICE, policy=rules,
                count=count, hits=hits, rates=rates, tickets=tickets, alerts=alerts,
                breakdown=breakdown, total_deduction=total, score=max(ZERO, FULL-total),
                department_ranking=ranking)


def fixed(n):
    return format(n, "f")


def reasons(keys):
    return "、".join(LABELS[k] for k in keys) or "无"


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", f"全部考核参数均为{TAG}。{NOTICE}", "",
             f"共 {r['count']} 单，原始扣分 {r['total_deduction']}，得分 **{r['score']} / 100**。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['ticket_id'] or '全批次'} · {LABELS[a['code']]}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 指标对账", "", f"退单率严格超过 {p['bounce_limit_pct']}% 触发红线，按未舍入值判断。", "",
              "|指标|分子 / 总单数|比例|", "|---|---:|---:|"]
    for k, label in RATES.items():
        lines.append(f"|{label}|{r['hits'][k]} / {r['count']}|{r['rates'][k]}%|")
    lines += ["", "## 工单时效（实际秒数 / 上限秒数）", "",
              "|工单|部门|优先级|签收|办结|回访|原因|扣分|", "|---|---|---|---:|---:|---:|---|---:|"]
    for t in r["tickets"]:
        caps = p["caps"][t["priority"]]
        values = "|".join(f"{t[k]} / {caps[k]}" for k in STAGES)
        lines.append(f"|{t['id']}|{t['department']}|{t['priority']}|{values}|{reasons(t['causes'])}|{t['deduction']}|")
    lines += ["", "## 扣分明细", "", "|原因|次数|每次扣分|小计|", "|---|---:|---:|---:|"]
    for k, b in r["breakdown"].items():
        lines.append(f"|{LABELS[k]}|{b['count']}|{p['points'][k]}|{b['deduction']}|")
    lines += ["", "## 部门根因排名", "", "|部门|工单数|原因及次数|原始扣分|", "|---|---:|---|---:|"]
    for d in r["department_ranking"]:
        detail = "、".join(f"{LABELS[k]} × {v}" for k, v in d["causes"].items() if v)
        lines.append(f"|{d['department']}|{d['count']}|{detail or '无'}|{d['deduction']}|")
    return "\n".join(lines)


def build_demo_data():
    def sample(code, dept, priority, accepted, resolved, callback, bad=False):
        stamps = ["2025-01-01T" + t for t in ("08:00:00", accepted, resolved, callback)]
        return dict(id=code, department=dept, priority=priority, **dict(zip(TIMES, stamps)),
                    bounced=bad, repeated=bad, satisfied=not bad)

    return dict(tickets=[
        sample("A", "甲组", "complex", "08:30:00", "12:00:00", "13:00:00"),
        sample("B", "乙组", "normal", "08:31:00", "11:00:00", "13:01:00"),
        sample("C", "甲组", "urgent", "08:05:00", "10:05:01", "10:20:00", True),
    ])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(raw):
    if len(raw) > 16 or "e" in raw.lower() or raw.endswith(("NaN", "Infinity")):
        raise ValueError("只接受有限定点数")
    return D(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=parse_number,
            parse_float=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
