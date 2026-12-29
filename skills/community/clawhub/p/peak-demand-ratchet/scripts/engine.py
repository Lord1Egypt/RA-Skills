#!/usr/bin/env python3
"""基本电费需量申报与超限测算。"""
import argparse
import json
import re
import sys
from calendar import monthrange
from datetime import datetime
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "基本电费需量申报与超限测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须由专业人员复核，不构成最终审计或结算依据。"
ZERO = D(0)


def number(value, key="数值", *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 限普通十进制，整数最多18位，小数最多6位")
    n = D(raw)
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 必须为{'正数' if positive else '非负数'}")
    return n or ZERO


def integer(value, key, low, high):
    n = number(value, key)
    if n != n.to_integral_value() or not low <= n <= high:
        raise ValueError(f"{key} 须为 {low} 至 {high} 的整数")
    return int(n)


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, key, maximum, minimum=1):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{key} 需要 {minimum} 至 {maximum} 条")
    return value


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def declarations(rows):
    result = {}
    for row in array(rows, "declarations", 100):
        fields(row, "id kw")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,40}", name):
            raise ValueError("申报 id 格式无效")
        kw = number(row["kw"], "kw", positive=True)
        if name in result or kw in result.values():
            raise ValueError("申报 id 或需量重复")
        result[name] = kw
    return result


def tariffs(rows, history):
    schedule = {}
    for row in array(rows, "schedule", 12):
        fields(row, "from_month floor_kw rate lookback ratchet_pct bands")
        start = integer(row["from_month"], "from_month", 1, 12)
        if (not schedule and start != 1) or start <= max(schedule, default=0):
            raise ValueError("费表须从1月开始，生效月份严格递增")
        window = integer(row["lookback"], "lookback", 0, 12)
        pct = number(row["ratchet_pct"], "ratchet_pct")
        if pct > 100 or bool(window) != bool(pct) or window > len(history) + start - 1:
            raise ValueError("回溯月数与比例不匹配、比例超过100或历史不足")
        bands = []
        previous = ZERO
        for band in array(row["bands"], "bands", 32):
            fields(band, "up_to_pct multiplier")
            limit = band["up_to_pct"]
            if previous is None:
                raise ValueError("无上限档必须在最后")
            if limit is not None:
                limit = number(limit, "up_to_pct")
                if limit <= previous:
                    raise ValueError("超限百分比上界必须从正数严格递增")
            bands.append((limit, number(band["multiplier"], "multiplier", positive=True)))
            previous = limit
        if previous is not None:
            raise ValueError("末档须为 null 上界")
        schedule[start] = (number(row["floor_kw"], "floor_kw"),
                           number(row["rate"], "rate", positive=True), window, pct, bands)
    return schedule


def measure(rows, year, minutes, alerts):
    # 月边界与读数均使用年初起算的分钟偏移，避免跨年日期溢出。
    edges = [ZERO]
    for month in range(1, 13):
        edges.append(edges[-1] + D(monthrange(year, month)[1]) * 1440)
    peaks = [ZERO] * 12
    cursor = ZERO
    month = 0

    def gap(end):
        if cursor < end:
            alerts.append(dict(level="CRITICAL", code="GAP",
                               message=f"年初起第 {plain(cursor)} 至 {plain(end)} 分钟缺测（右端不含）"))

    for row in array(rows, "intervals", int(edges[-1] / minutes)):
        fields(row, "start kwh", "repeat")
        stamp = row["start"]
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", stamp):
            raise ValueError("start 格式须为 YYYY-MM-DDTHH:MM")
        dt = datetime.fromisoformat(stamp)
        start = edges[dt.month - 1] + D(dt.day - 1) * 1440 + D(dt.hour) * 60 + dt.minute
        count = integer(row.get("repeat", 1), "repeat", 1, int(edges[-1] / minutes))
        end = start + minutes * count
        if dt.year != year or start % minutes or start < cursor or end > edges[-1]:
            raise ValueError(f"{stamp} 跨年、未对齐、重复、重叠或逆序")
        gap(start)
        demand = number(row["kwh"], "kwh") * 60 / minutes
        while edges[month + 1] <= start:
            month += 1
        while True:
            peaks[month] = max(peaks[month], demand)
            if end <= edges[month + 1]:
                break
            month += 1
        cursor = end
    gap(edges[-1])
    return peaks


def bill(name, kw, peaks, history, schedule, alerts):
    months = []
    total = ZERO
    past = history.copy()
    for month, peak in enumerate(peaks, 1):
        if month in schedule:
            floor, rate, window, pct, bands = schedule[month]
        ratchet = max(past[-window:]) * pct / 100 if window else ZERO
        past.append(peak)
        base = max(kw, floor, ratchet)
        excess = max(ZERO, peak - base)
        used = surcharge = ZERO
        for limit, multiplier in bands:
            stop = excess if limit is None else min(excess, base * limit / 100)
            surcharge += (stop - used) * multiplier * rate
            used = stop
            if used == excess:
                break
        # 两个独立账项分别取分，月费与年费直接加总。
        basic = money(base * rate)
        extra = money(surcharge)
        charge = D(basic) + D(extra)
        total += charge
        months.append(dict(month=month, peak_kw=plain(peak), floor_kw=plain(floor),
                           ratchet_kw=plain(ratchet), base_kw=plain(base),
                           excess_kw=plain(excess), basic=basic, extra=extra, charge=money(charge)))
        if base > kw:
            alerts.append(dict(level="WARNING", code="BASE_RAISED",
                               message=f"{name} 第{month}月计费基数抬升至 {plain(base)} kW"))
        if excess:
            alerts.append(dict(level="CRITICAL", code="EXCESS",
                               message=f"{name} 第{month}月超限 {plain(excess)} kW"))
    return dict(id=name, kw=plain(kw), annual=money(total), months=months)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        fields(data, "year minutes history_kw declarations schedule intervals")
        year = integer(data["year"], "year", 1000, 9999)
        minutes = number(data["minutes"], "minutes", positive=True)
        if minutes != minutes.to_integral_value() or D(60) % minutes:
            raise ValueError("minutes 必须为60的正整数约数")
        history = [number(v, "history_kw") for v in array(data["history_kw"], "history_kw", 12, 0)]
        levels = declarations(data["declarations"])
        schedule = tariffs(data["schedule"], history)
        alerts = []
        peaks = measure(data["intervals"], year, minutes, alerts)
        ranking = []
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, year=year, minutes=int(minutes),
                      complete=not alerts, ranking=ranking, alerts=alerts)
        if alerts:
            return report
        for name, kw in levels.items():
            ranking.append(bill(name, kw, peaks, history, schedule, alerts))
        ranking.sort(key=lambda plan: (D(plan["annual"]), D(plan["kw"])))
        best = ranking[0]
        for plan in ranking:
            plan["annual_gap"] = money(D(plan["annual"]) - D(best["annual"]))
            for row, reference in zip(plan["months"], best["months"]):
                delta = D(row["charge"]) - D(reference["charge"])
                row["premium"] = money(max(ZERO, delta))
                if delta > ZERO:
                    alerts.append(dict(level="WARNING", code="PREMIUM",
                                       message=f"{plan['id']} 第{row['month']}月较 {best['id']} 多付 {money(delta)} 元"))
        return report


def build_demo_data():
    return dict(year=2025, minutes=15, history_kw=[900, 1000],
                declarations=[dict(id="甲", kw=800), dict(id="乙", kw=950)],
                schedule=[dict(from_month=1, floor_kw=820, rate=38, lookback=2, ratchet_pct=85,
                               bands=[dict(up_to_pct=5, multiplier=1),
                                      dict(up_to_pct=None, multiplier=2)])],
                intervals=[dict(start="2025-01-01T00:00", kwh=195, repeat=17376),
                           dict(start="2025-07-01T00:00", kwh=235, repeat=2976),
                           dict(start="2025-08-01T00:00", kwh=195, repeat=14688)])


def escape_underscores(text):
    return text.replace("_", r"\_")


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"{report['year']} 年 · {report['minutes']} 分钟 · 规则及阈值均为{POLICY}",
             "", NOTICE, "", "## 年费排名（元）", ""]
    if report["complete"]:
        lines += ["|名次|方案|申报 kW|年费|较首位多付|", "|---:|---|---:|---:|---:|"]
        for rank, plan in enumerate(report["ranking"], 1):
            name = escape_underscores(plan["id"])
            lines.append(f"|{rank}|{name}|{plan['kw']}|{plan['annual']}|{plan['annual_gap']}|")
        for plan in report["ranking"]:
            lines += ["", f"## {escape_underscores(plan['id'])} 月度明细（kW、元）", "",
                      "|月|峰值|合同下限|历史下限|基数|超限|基本费|超限费|月费|较首位多付|",
                      "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
            lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in plan["months"])
    else:
        lines.append("计量不完整，暂停排名。")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {escape_underscores(a['message'])}"
                 for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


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
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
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
