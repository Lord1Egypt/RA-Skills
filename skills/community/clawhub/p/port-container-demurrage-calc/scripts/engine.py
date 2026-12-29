#!/usr/bin/env python3
"""港口与堆场费用及靠泊周转辅助核算。"""

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "港口/堆场集装箱滞港费（Demurrage）、滞箱费（Detention）阶梯计费与靠泊周转审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅供测算，不构成最终审计结论。请复核合同、停钟凭证及账单。"
ZERO, ONE, CENT = D("0"), D("1"), D("0.01")
DAY = timedelta(days=1)
TYPES = ("20GP", "40GP", "40HQ", "Reefer", "DG")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(value):
    require(isinstance(value, list) and value, "须提供非空数组")
    return value


def number(value, key, whole=False):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?", str(value)),
            f"{key} 须为最多12位整数、2位小数的十进制数")
    n = D(value)
    require(n >= ZERO, f"{key} 不能为负")
    if whole:
        require(n == n.to_integral_value(), f"{key} 须为整数")
        return abs(n).quantize(ONE, rounding=ROUND_HALF_UP)
    return rounded(abs(n))


def rounded(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def stamp(value, time=False):
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}" + (r"T[0-9]{2}:[0-9]{2}" if time else "")
    require(isinstance(value, str) and re.fullmatch(pattern, value), "日期或时刻格式错误")
    return (datetime if time else date).fromisoformat(value)


def tariff(obj):
    fields(obj, "free_days basis slabs")
    free = number(obj["free_days"], "free_days", True)
    basis = obj["basis"]
    require(basis in ("working", "calendar"), "basis 无效")
    slabs = rows(obj["slabs"])
    lower = ZERO
    rates = []
    for i, slab in enumerate(slabs):
        fields(slab, "through daily")
        upper = slab["through"]
        if i == len(slabs) - 1:
            require(upper is None, "末档必须开放")
        else:
            upper = number(upper, "through", True)
            require(upper > lower, "阶梯上限必须递增")
        rates.append((upper, number(slab["daily"], "daily")))
        lower = upper
    return free, basis, rates


def stops(items, start, end):
    require(isinstance(items, list), "stops 须为数组")
    days = {}
    for item in items:
        fields(item, "start end reason")
        a, b = stamp(item["start"]), stamp(item["end"])
        reason = item["reason"]
        require(reason in ("force_majeure", "port_congestion"), "停钟原因无效")
        require(start <= a < b <= end, "停钟区间越界或为空")
        while a < b:
            require(a not in days, "停钟区间重叠")
            days[a] = reason
            a += DAY
    return days


def phase(kind, start, end, plan, paused, live):
    free, basis, rates = plan
    remaining = free
    charged = skipped = ZERO
    current = start
    while current < end:
        if current in paused:
            skipped += ONE
        elif not remaining:
            charged += ONE
        elif basis == "calendar" or current.weekday() < 5:
            remaining -= ONE
        current += DAY

    amount = rounded(ZERO)
    bands = []
    used = ZERO
    for upper, daily in rates:
        if used == charged:
            break
        count = (min(upper, charged) if upper is not None else charged) - used
        fee = count * daily
        bands.append(dict(days=count, daily=daily, fee=fee))
        amount += fee
        used += count
    return dict(kind=kind, start=str(start), end=str(end), live=live, basis=basis,
                free_days=free, free_left=remaining, stopped_days=skipped,
                charged_days=charged, bands=bands, amount=amount)


def container(c, as_of, plans, alerts):
    fields(c, "id type mode discharge", "gate_out empty_return invoice stops")
    cid, kind, mode = c["id"], c["type"], c["mode"]
    require(isinstance(cid, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", cid),
            "箱号格式错误")
    require(kind in TYPES and kind in plans, "箱型或费表缺失")
    require(mode in ("split", "combined"), "计费模式无效")
    require("empty_return" not in c or "gate_out" in c, "还箱前须出闸")
    start = stamp(c["discharge"])
    gate = stamp(c["gate_out"]) if "gate_out" in c else as_of
    end = stamp(c["empty_return"]) if "empty_return" in c else as_of
    require(start <= gate <= end <= as_of, "箱事件顺序错误或晚于快照")
    require(D((end - start).days) <= D("3660"), "单箱跨度超过3660日")
    paused = stops(c.get("stops", []), start, end)
    live = "empty_return" not in c
    in_port = "gate_out" not in c
    plan = plans[kind]
    if mode == "combined":
        periods = [("combined", start, end, live)]
    else:
        periods = [("demurrage", start, gate, in_port)]
        if not in_port:
            periods.append(("detention", gate, end, live))

    def alert(level, code):
        alerts.append(dict(id=cid, level=level, code=code))

    phases = []
    credit = rounded(ZERO)
    for name, a, b, active in periods:
        require(name in plan, f"缺少 {name} 费表")
        p = phase(name, a, b, plan[name], paused, active)
        phases.append(p)
        if p["stopped_days"]:
            credit += phase(name, a, b, plan[name], {}, active)["amount"] - p["amount"]
        if active and p["free_left"] <= D("2"):
            alert("CRITICAL", "FREE_TIME_LOW")
    if paused:
        alert("WARNING", "CLOCK_STOP")
    plug_days = D((gate - start).days) if kind == "Reefer" else ZERO
    plug = plug_days * plan.get("plug_daily", rounded(ZERO))
    total = sum((p["amount"] for p in phases), plug)
    invoice = delta = None
    if "invoice" in c:
        invoice = number(c["invoice"], "invoice")
        delta = invoice - total
        if delta > CENT:
            alert("CRITICAL", "OVERCHARGE")
    return dict(id=cid, type=kind, mode=mode, live=live, phases=phases,
                stops=c.get("stops", []), credit=credit, plug_days=plug_days,
                plug_fee=plug, total=total, invoice=invoice, delta=delta)


def berth(obj, alerts):
    fields(obj, "arrival departure moves min_mph max_hours")
    elapsed = stamp(obj["departure"], True) - stamp(obj["arrival"], True)
    seconds = D(elapsed.days) * D("86400") + D(elapsed.seconds)
    moves = number(obj["moves"], "moves", True)
    minimum = number(obj["min_mph"], "min_mph")
    maximum = number(obj["max_hours"], "max_hours")
    require(min(seconds, minimum, maximum) > ZERO, "靠泊时长及考核目标须为正")
    hour = D("3600")
    speed_ok = moves * hour >= minimum * seconds
    time_ok = seconds <= maximum * hour
    for ok, code in ((speed_ok, "LOW_MPH"), (time_ok, "BERTH_DELAY")):
        if not ok:
            alerts.append(dict(id=None, level="WARNING", code=code))
    return dict(moves=moves, hours=rounded(seconds / hour), max_hours=maximum,
                mph=rounded(moves * hour / seconds), min_mph=minimum,
                speed_ok=speed_ok, time_ok=time_ok)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of tariffs containers", "berth")
        as_of = stamp(data["as_of"])
        require(isinstance(data["tariffs"], dict), "tariffs 须为对象")
        plans = {}
        for kind, config in data["tariffs"].items():
            require(kind in TYPES, "未知箱型")
            fields(config, "plug_daily" if kind == "Reefer" else "",
                   "combined demurrage detention")
            require("combined" in config or "demurrage" in config, "缺少计费方案")
            require(("demurrage" in config) == ("detention" in config), "分段费表须成对")
            plans[kind] = {k: number(v, k) if k == "plug_daily" else tariff(v)
                           for k, v in config.items()}
        seen = set()
        boxes, alerts = [], []
        for item in rows(data["containers"]):
            box = container(item, as_of, plans, alerts)
            require(box["id"] not in seen, "箱号重复")
            seen.add(box["id"])
            boxes.append(box)
        kpi = berth(data["berth"], alerts) if "berth" in data else None
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=str(as_of),
                    containers=boxes, total=sum(b["total"] for b in boxes),
                    live_total=sum((b["total"] for b in boxes if b["live"]), rounded(ZERO)),
                    berth=kpi, alerts=alerts)


def demo():
    plan = dict(free_days=5, basis="calendar",
                slabs=[dict(through=5, daily=85), dict(through=None, daily=150)])
    return dict(as_of="2026-06-16",
                tariffs={"Reefer": dict(demurrage=plan, detention=plan, plug_daily=20),
                         "40HQ": dict(combined=plan)},
                containers=[
                    dict(id="A", type="Reefer", mode="split", discharge="2026-06-01",
                         gate_out="2026-06-13", empty_return="2026-06-15",
                         stops=[dict(start="2026-06-02", end="2026-06-03",
                                     reason="port_congestion")], invoice=920),
                    dict(id="B", type="40HQ", mode="combined", discharge="2026-06-13"),
                    dict(id="C", type="40HQ", mode="combined", discharge="2026-06-15")],
                berth=dict(arrival="2026-06-01T08:00", departure="2026-06-01T18:00",
                           moves=300, min_mph=25, max_hours=9))


def markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"截至 {r['as_of']}，全队累计 USD {r['total']}，其中在途 {r['live_total']}。",
             "", "## 预警", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['id'] or '船舶'} · {a['code']}")
    if not r["alerts"]:
        lines.append("无预警。")
    for b in r["containers"]:
        lines += ["", f"## {b['id']} · {b['type']} · {b['mode']}", "",
                  "|阶段|起日|止日（不含）|免费余额|停钟日|计费日|日数 × 单价|金额|",
                  "|---|---|---|---:|---:|---:|---|---:|"]
        for p in b["phases"]:
            detail = " + ".join(f"{x['days']} × {x['daily']}" for x in p["bands"])
            lines.append(f"|{p['kind']}{'（在途）' if p['live'] else ''}|{p['start']}|"
                         f"{p['end']}|{p['free_left']}|{p['stopped_days']}|"
                         f"{p['charged_days']}|{detail or '—'}|{p['amount']}|")
        lines += ["", f"停钟已减 {b['credit']}，冷藏插电监控 {b['plug_days']} 日计 {b['plug_fee']}，"
                  f"合计 **{b['total']}**。"]
        for s in b["stops"]:
            lines.append(f"- {s['reason']} [{s['start']}, {s['end']})")
        if b["invoice"] is not None:
            lines.append(f"\n账单 {b['invoice']}，账单减合计 {b['delta']}。")
    k = r["berth"]
    if k:
        lines += ["", "## 靠泊周转", "",
                  f"{k['moves']} 次吊运，效率 {k['mph']} 次/小时（最低 {k['min_mph']}，"
                  f"{'达标' if k['speed_ok'] else '未达标'}），周转 {k['hours']} 小时"
                  f"（最高 {k['max_hours']}，{'达标' if k['time_ok'] else '未达标'}）。"]
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def literal(token):
    require(re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?", token), "数字格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=literal, parse_float=literal, parse_constant=literal)
        report = calculate(data)
        print(markdown(report) if args.format == "md" else json.dumps(
            report, ensure_ascii=False, indent=2, default=lambda n: format(n, "f")))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
