#!/usr/bin/env python3
"""调休、加班现金和班次津贴辅助预审。"""
import argparse
from collections import deque
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "员工加班调休池过期核销、夜班/轮班津贴与法定节假日 300% 强制计薪合规审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供人力资源辅助预审，不构成最终审计结论或劳动仲裁意见。"
ZERO = D("0")
RATES = {"weekday": D("1.5"), "rest": D("2"), "holiday": D("3")}
DEFAULTS = dict(valid_days=90, warn_days=7, cap_hours=40, night_rate=30, heat_rate=20)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    check(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
          f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, positive=False):
    check(not isinstance(value, bool) and isinstance(value, (str, int, D))
          and re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,2})?", str(value)),
          f"{key} 须为普通十进制数，整数最多18位，小数最多2位")
    n = D(value)
    check(n > ZERO if positive else n >= ZERO, f"{key} 超出范围")
    return n or ZERO


def token(raw):
    check("e" not in raw.lower(), "禁止科学计数法")
    return number(raw, "JSON 数值")


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def identifier(obj, seen):
    key = obj["id"]
    check(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key)
          and key not in seen, "id 格式无效或重复")
    seen.add(key)
    return key


def day(value):
    check(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
          "日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def fmt(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def policy(raw):
    fields(raw, "", " ".join(DEFAULTS))
    p = {k: number(raw.get(k, v), k, k != "warn_days") for k, v in DEFAULTS.items()}
    for key in ("valid_days", "warn_days"):
        check(p[key] == p[key].to_integral_value(), "天数须为整数")
    check(p["warn_days"] <= p["valid_days"], "预警天数超过有效期")
    return p


def employee(person, cutoff, p, people, ids, alerts):
    fields(person, "id hourly_rate events", "termination")
    who = identifier(person, people)
    rate = number(person["hourly_rate"], "hourly_rate", True)
    end = day(person["termination"]) if "termination" in person else None
    check(end is None or end <= cutoff, "离职日晚于审计日")
    events = person["events"]
    check(isinstance(events, list) and events, "events 须为非空数组")
    open_lots = deque()
    lots, uses, charges = [], [], []
    balance = peak = ZERO

    def alert(ref, code, message, level="CRITICAL"):
        alerts.append(dict(employee_id=who, event_id=ref, level=level, code=code,
                           message=message))

    def charge(ref, when, kind, units, price, paid):
        due = money(units * price)
        gap = max(ZERO, due - paid)
        charges.append(dict(event_id=ref, date=when.isoformat(), kind=kind, units=units,
                            unit_price=price, due=due, paid=paid, gap=gap))
        if gap:
            alert(ref, kind.upper() + "_SHORT", f"{kind} 少付 {money(gap)} 元")

    def settle(when, terminating=False):
        nonlocal balance
        while open_lots and (open_lots[0]["expires"] <= when or terminating):
            lot = open_lots.popleft()
            expired = lot["expires"] <= when
            kind = "expiry" if expired else "termination"
            hours = lot["remaining"]
            balance -= hours
            lot.update(remaining=ZERO, cash_hours=hours, status=kind)
            charge(lot["id"], lot["expires"] if expired else when, kind, hours,
                   rate * RATES["rest"], lot["cashout_paid"])

    previous = None
    for event in events:
        fields(event, "id date kind", "hours paid comp_hours cashout_paid night heat night_paid heat_paid")
        ref = identifier(event, ids)
        when = day(event["date"])
        check((previous is None or when >= previous) and when <= (end or cutoff),
              "流水倒序或晚于离职日、审计日")
        if when != previous:
            settle(when)
            daily = ZERO
            shift_seen = False
            previous = when
        kind = event["kind"]
        if kind == "shift":
            fields(event, "id date kind night heat night_paid heat_paid")
            check(not shift_seen, "同日班次记录重复")
            shift_seen = True
            for name in ("night", "heat"):
                check(type(event[name]) is bool, f"{name} 须为布尔值")
                paid = number(event[name + "_paid"], name + "_paid")
                charge(ref, when, name, D("1") if event[name] else ZERO,
                       p[name + "_rate"], paid)
            continue

        check(kind in (*RATES, "leave"), "kind 无效")
        if kind == "leave":
            fields(event, "id date kind hours")
        else:
            fields(event, "id date kind hours paid", "comp_hours cashout_paid")
        hours = number(event["hours"], "hours", True)
        daily += hours
        check(daily <= D("24"), "单日加班与调休合计超过24小时")
        if kind == "leave":
            check(hours <= balance, "调休超出当时可用余额")
            while hours:
                lot = open_lots[0]
                used = min(hours, lot["remaining"])
                lot["remaining"] -= used
                balance -= used
                hours -= used
                uses.append(dict(event_id=ref, date=when.isoformat(), credit_id=lot["id"],
                                 hours=used))
                if not lot["remaining"]:
                    lot["status"] = "used"
                    open_lots.popleft()
            continue

        comp = number(event.get("comp_hours", 0), "comp_hours")
        check(comp <= hours, "转调休时数超过加班时数")
        if kind != "rest" and comp:
            alert(ref, kind.upper() + "_COMP", "法定节假日禁止调休抵薪，须付300%现金"
                  if kind == "holiday" else "工作日禁止调休抵薪，须付150%现金")
            comp = ZERO
        charge(ref, when, kind, hours - comp, rate * RATES[kind], number(event["paid"], "paid"))
        payout = number(event.get("cashout_paid", 0), "cashout_paid")
        check(comp or not payout, "无有效调休批次却填报折现款")
        if comp:
            ordinal = D(when.toordinal()) + p["valid_days"]
            check(ordinal <= D(date.max.toordinal()), "到期日越界")
            lot = dict(id=ref, accrued=when, expires=date.fromordinal(int(ordinal)),
                       credited=comp, remaining=comp, cash_hours=ZERO,
                       cashout_paid=payout, status="open")
            open_lots.append(lot)
            lots.append(lot)
            before = balance
            balance += comp
            peak = max(peak, balance)
            if before <= p["cap_hours"] < balance:
                alert(ref, "CAP", f"调休余额 {fmt(balance)} 小时超过拟议上限", "WARNING")

    settle(end or cutoff, end is not None)
    for lot in lots:
        check(lot["cash_hours"] or not lot["cashout_paid"], "未折现批次不能登记折现款")
        if lot["remaining"]:
            days = D((lot["expires"] - cutoff).days)
            if days <= p["warn_days"]:
                alert(lot["id"], "EXPIRING", f"剩余 {fmt(lot['remaining'])} 小时将在 "
                      f"{fmt(days)} 天后到期", "WARNING")
        for key in ("accrued", "expires"):
            lot[key] = lot[key].isoformat()
    return dict(id=who, hourly_rate=rate, termination=person.get("termination"),
                balance=balance, peak=peak, lots=lots, uses=uses, charges=charges,
                shortfall=sum((c["gap"] for c in charges), ZERO))


def serialize(obj):
    if isinstance(obj, D):
        return fmt(obj)
    if isinstance(obj, list):
        return [serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {k: serialize(v) for k, v in obj.items()}
    return obj


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of employees", "policy")
        cutoff = day(data["as_of"])
        p = policy(data.get("policy", {}))
        check(isinstance(data["employees"], list) and data["employees"], "employees 须为非空数组")
        people, ids, alerts = set(), set(), []
        rows = [employee(item, cutoff, p, people, ids, alerts) for item in data["employees"]]
        return serialize(dict(title=TITLE, disclaimer=NOTICE, policy_tag=TAG, policy=p,
                              as_of=data["as_of"], employees=rows, alerts=alerts,
                              shortfall=sum((r["shortfall"] for r in rows), ZERO)))


def build_demo_data():
    return dict(as_of="2026-05-10", policy=dict(valid_days=30, cap_hours=10),
                employees=[dict(id="E01", hourly_rate=50, events=[
                    dict(id="R1", date="2026-04-01", kind="rest", hours=8, comp_hours=8, paid=0),
                    dict(id="L1", date="2026-04-03", kind="leave", hours=3),
                    dict(id="R2", date="2026-04-15", kind="rest", hours=8, comp_hours=8, paid=0),
                    dict(id="W1", date="2026-04-16", kind="weekday", hours=2, paid=150),
                    dict(id="H1", date="2026-05-01", kind="holiday", hours=4, comp_hours=4, paid=0),
                    dict(id="S1", date="2026-05-02", kind="shift", night=True, heat=True,
                         night_paid=30, heat_paid=10)])])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"截至 {r['as_of']}，合计待补 **{r['shortfall']} 元**。",
             "", f"参数（{TAG}）有效期 {p['valid_days']} 天，提前 {p['warn_days']} 天预警，"
             f"上限 {p['cap_hours']} 小时，夜班 / 高温每班 {p['night_rate']} / {p['heat_rate']} 元。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['employee_id']} / {a['event_id']} "
                     f"`{a['code']}` {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    labels = dict(weekday="工作日150%", rest="休息日200%", holiday="法定节假日300%",
                  night="夜班", heat="高温", expiry="到期200%", termination="离职200%")
    for e in r["employees"]:
        lines += ["", f"## {e['id']} · 待补 {e['shortfall']} 元", "",
                  f"时薪 {e['hourly_rate']} 元，余额 {e['balance']} 小时，峰值 {e['peak']} 小时。",
                  "", "|日期|流水|项目|小时或班次|单价|应付|已付|缺口|", "|---|---|---|---:|---:|---:|---:|---:|"]
        for c in e["charges"]:
            lines.append(f"|{c['date']}|{c['event_id']}|{labels[c['kind']]}|{c['units']}|"
                         f"{c['unit_price']}|{c['due']}|{c['paid']}|{c['gap']}|")
        if e["lots"]:
            lines += ["", "### 调休批次（小时）", "", "|来源|取得|到期|入账|余额|折现|状态|",
                      "|---|---|---|---:|---:|---:|---|"]
            for b in e["lots"]:
                lines.append(f"|{b['id']}|{b['accrued']}|{b['expires']}|{b['credited']}|"
                             f"{b['remaining']}|{b['cash_hours']}|{b['status']}|")
            lines.append("")
            for u in e["uses"]:
                lines.append(f"- {u['date']} {u['event_id']} 核销 {u['credit_id']} 共 {u['hours']} 小时")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
