#!/usr/bin/env python3
"""脱敏广告竞价、底价收益与日预算仿真。"""
import argparse
import json
import re
import sys
from bisect import bisect_left
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "广告竞价（一价/二价 GSP/VCG）、日预算匀速消耗（Pacing）与底价（Floor Price）收益仿真器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助仿真，不构成最终审计结论或实际收益承诺。"
ZERO, ONE, DAY, PCT = map(D, ("0", "1", "24", "100"))
MODES = ("FIRST_PRICE", "GSP", "VCG")


def number(v, key, maximum=D("999999999999999999"), positive=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,8})?", str(v)):
        raise ValueError(f"{key} 格式错误，最多18位整数、8位小数")
    n = D(v)
    if n < ZERO or n > maximum or (positive and not n):
        raise ValueError(f"{key} 超出范围")
    return n or ZERO


def fmt(n, exact=False):
    value = n if exact else n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    if value == value.to_integral_value():
        return str(int(value))
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required}，可选 {optional or '无'}")


def rows(v, key, low=1, high=1000):
    if not isinstance(v, list) or not low <= len(v) <= high:
        raise ValueError(f"{key} 须为 {low} 至 {high} 项数组")
    return v


def identifier(row, seen):
    key = row["id"]
    if type(key) is not str or not re.fullmatch(r"[\w.-]{1,64}", key) or key in seen:
        raise ValueError("id 无效或重复")
    seen.add(key)
    return key


def rank(bids, floor):
    seen, ranked = set(), []
    for b in rows(bids, "bids", 0):
        fields(b, "id bid quality pctr")
        key = identifier(b, seen)
        bid = number(b["bid"], "bid", positive=True)
        weight = number(b["quality"], "quality", ONE, True) * number(b["pctr"], "pctr", ONE, True)
        if bid >= floor:
            ranked.append((bid * weight, key, bid, weight))
    return sorted(ranked, key=lambda item: (-item[0], item[1]))


def clear(ranked, slots, floor, mode):
    # 自末位向前累积移除赢家后其他竞买人获得的增量价值。
    winners = []
    externality = ZERO
    for i in reversed(range(min(len(slots), len(ranked)))):
        score, key, bid, weight = ranked[i]
        next_score = ranked[i + 1][0] if i + 1 < len(ranked) else ZERO
        next_slot = slots[i + 1] if i + 1 < len(slots) else ZERO
        externality += (slots[i] - next_slot) * next_score
        clicks = slots[i] * weight
        charge = {"FIRST_PRICE": score * slots[i], "GSP": next_score * slots[i],
                  "VCG": externality}[mode]
        charge = max(floor * clicks, charge)
        surplus = score * slots[i] - charge
        if next_score > score or surplus < ZERO:
            raise ValueError("排名或支付与出价冲突")
        winners.append(dict(slot=i + 1, id=key, score=fmt(score, True), bid=fmt(bid),
                            price=fmt(charge / clicks), surplus=fmt(surplus, True)))
    return list(reversed(winners))


def sweep(data, warn, critical, alerts):
    history = rows(data["history"], "history", high=100000)
    tops, seconds = [], []
    for pair in history:
        high, low = (number(v, "history") for v in rows(pair, "history pair", 2, 2))
        if low > high:
            raise ValueError("历史次高价超过最高价")
        if high:
            tops.append(high)
            seconds.append(low)
    tops.sort()
    seconds.sort(reverse=True)
    excess_base = sum(seconds, ZERO)
    floors = sorted(number(v, "floors") for v in rows(data["floors"], "floors"))
    if len(set(floors)) != len(floors):
        raise ValueError("候选底价重复")
    keep = ONE - number(data.get("fee_pct", 0), "fee_pct", PCT) / PCT
    total = D(len(history))
    results, best, best_net = [], None, -ONE
    # 次高价超过底价的记录必然成交，故可独立累加这部分溢价。
    for floor in floors:
        while seconds and seconds[-1] <= floor:
            excess_base -= seconds.pop()
        filled = D(len(tops)) - D(bisect_left(tops, floor))
        net = (floor * (filled - D(len(seconds))) + excess_base) * keep / D(1000)
        results.append(dict(floor=fmt(floor), filled=int(filled), fill_pct=fmt(filled * PCT / total),
                            net_revenue=fmt(net), ecpm=fmt(net * D(1000) / total)))
        if filled * PCT < warn * total:
            level = "CRITICAL" if filled * PCT < critical * total else "WARN"
            alerts.append(dict(level=level, code="LOW_FILL", target=fmt(floor)))
        elif net > best_net:
            best, best_net = fmt(floor), net
    return results, best


def simulate(row, seen, peak, minimum, alerts):
    fields(row, "id budget mode hourly")
    key = identifier(row, seen)
    budget = number(row["budget"], "budget", positive=True)
    mode = row["mode"]
    if mode not in ("unpaced", "even"):
        raise ValueError("mode 无效")
    # 以金额乘24记账，避免分时预算循环小数引起提前耗尽。
    spent = ZERO
    end = None
    curve = []
    for i, v in enumerate(rows(row["hourly"], "hourly", 24, 24)):
        demand = number(v, "hourly")
        hour = D(i)
        cap = budget * (hour + ONE if mode == "even" else DAY)
        before = spent
        spent = min(cap, before + DAY * demand)
        if spent == budget * DAY and end is None:
            end = DAY if mode == "even" else hour + (spent - before) / (DAY * demand)
            if end < peak:
                alerts.append(dict(level="CRITICAL", code="EARLY_DEPLETION", target=key))
        curve.append(fmt(spent / DAY))
    if spent * PCT < minimum * budget * DAY:
        alerts.append(dict(level="WARN", code="UNDER_DELIVERY", target=key))
    return dict(id=key, mode=mode, budget=fmt(budget), spent=fmt(spent / DAY),
                spend_pct=fmt(spent * PCT / (budget * DAY)),
                exhausted_at=None if end is None else fmt(end), cumulative=curve)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, "slots floor bids floors history campaigns", "fee_pct policy")
        p = data.get("policy", {})
        fields(p, "", "warn_fill_pct critical_fill_pct peak_hour min_spend_pct")
        warn = number(p.get("warn_fill_pct", 80), "warn_fill_pct", PCT)
        critical = number(p.get("critical_fill_pct", 50), "critical_fill_pct", PCT)
        peak = number(p.get("peak_hour", 12), "peak_hour", DAY, True)
        minimum = number(p.get("min_spend_pct", 85), "min_spend_pct", PCT)
        if critical > warn or peak != peak.to_integral_value() or peak >= DAY:
            raise ValueError("填充率阈值冲突或峰值小时无效")
        slots = [number(v, "slots", ONE, True) for v in rows(data["slots"], "slots")]
        if slots != sorted(slots, reverse=True):
            raise ValueError("广告位系数须降序或相等")
        floor = number(data["floor"], "floor")
        ranked = rank(data["bids"], floor)
        alerts, seen = [], set()
        results, best = sweep(data, warn, critical, alerts)
        campaigns = [simulate(row, seen, peak, minimum, alerts)
                     for row in rows(data["campaigns"], "campaigns")]
        return dict(policy=POLICY, disclaimer=NOTICE,
                    thresholds=dict(warn_fill_pct=fmt(warn), critical_fill_pct=fmt(critical),
                                    peak_hour=int(peak), min_spend_pct=fmt(minimum)),
                    floor=fmt(floor), auctions={m: clear(ranked, slots, floor, m) for m in MODES},
                    sweep=results, best_floor=best, campaigns=campaigns, alerts=alerts)


def build_demo_data():
    return dict(slots=[1, "0.6"], floor=2,
                bids=[dict(id="A", bid=6, quality="0.8", pctr="0.05"),
                      dict(id="B", bid=5, quality=1, pctr="0.06"),
                      dict(id="C", bid=3, quality=1, pctr="0.04")],
                floors=[1, 3, 7], history=[[1, 0], [2, 1], [3, 2], [4, 2], [5, 3], [6, 4]], fee_pct=10,
                campaigns=[dict(id="快速", budget=240, mode="unpaced", hourly=[30]*12+[40]*12),
                           dict(id="匀速", budget=240, mode="even", hourly=[30]*12+[40]*12),
                           dict(id="低量", budget=240, mode="even", hourly=[6]*24)])


def render_markdown(r):
    t = r["thresholds"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"策略均为{POLICY}。填充率低于 {t['warn_fill_pct']}% 预警，低于 "
             f"{t['critical_fill_pct']}% 严重。峰值 {t['peak_hour']} 时，最低消耗 {t['min_spend_pct']}%。",
             "", "## 风险提示", ""]
    labels = {"LOW_FILL": "底价导致低填充", "EARLY_DEPLETION": "峰前耗尽", "UNDER_DELIVERY": "投放不足"}
    lines.extend(f"- **{a['level']}** {labels[a['code']]} {a['target']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", f"## 竞价清算（CPC 底价 {r['floor']}）", "",
              "|机制|位置|赢家|加权分|出价|成交 CPC|期望剩余|", "|---|---:|---|---:|---:|---:|---:|"]
    for mode, winners in r["auctions"].items():
        for w in winners:
            lines.append(f"|{mode}|{w['slot']}|{w['id']}|{w['score']}|{w['bid']}|{w['price']}|{w['surplus']}|")
        if not winners:
            lines.append(f"|{mode}|—|无成交|—|—|—|—|")
    lines += ["", "## 底价扫描", "", "|底价 CPM|成交数|填充率|净收益|净 eCPM|", "|---:|---:|---:|---:|---:|"]
    for s in r["sweep"]:
        lines.append(f"|{s['floor']}|{s['filled']}|{s['fill_pct']}%|{s['net_revenue']}|{s['ecpm']}|")
    lines += ["", f"满足填充要求的最优底价为 {r['best_floor'] or '无'}。", "", "## 日预算", "",
              "|计划|模式|预算|消耗|消耗率|耗尽时刻（小时）|", "|---|---|---:|---:|---:|---:|"]
    for c in r["campaigns"]:
        lines.append(f"|{c['id']}|{c['mode']}|{c['budget']}|{c['spent']}|{c['spend_pct']}%|"
                     f"{c['exhausted_at'] or '未耗尽'}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class NumericToken(str):
    """保留原始小数位，同时区分 JSON 数字与字符串 ID。"""


def token(raw):
    if "e" in raw.lower() or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法或非有限数")
    return NumericToken(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true")
    src.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            (sys.stdin.buffer.read().decode("utf-8-sig") if str(args.input) == "-"
             else args.input.read_text(encoding="utf-8-sig")), parse_float=token, parse_int=token,
            parse_constant=token, object_pairs_hook=unique)
        r = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(r))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
