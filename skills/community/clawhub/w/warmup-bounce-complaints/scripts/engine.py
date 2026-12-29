#!/usr/bin/env python3
"""邮件预热与投诉率预警，离线批次汇总。"""

import argparse
import json
import re
import sys
from collections import deque
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "邮件预热与投诉率预警"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为离线辅助工具，须经专业复核，不构成最终审计结论或发送授权。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
LIMIT = D("999999999999999999")
COUNTS = ("sent", "hard", "soft", "excluded", "complaints")
TOTALS = COUNTS + ("delivered", "eligible")
RULES = ("window_days", "min_sent", "min_eligible", "hard_pause_pct",
         "complaint_pause_pct", "growth_pct", "daily_cap", "pause_days")
DAY = timedelta(days=1)


def token(raw):
    if "e" in raw or "E" in raw or len(raw) > 40 or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", raw):
        raise ValueError("仅接受普通十进制数")
    return D(raw)


def number(value, key, low=ZERO, high=LIMIT):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数字")
    n = token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or not low <= n <= high:
        raise ValueError(f"{key} 超出范围 {low} 至 {high}")
    if key.endswith("_pct"):
        if n.as_tuple().exponent < -6:
            raise ValueError(f"{key} 最多六位小数")
        return n.normalize() if n else ZERO
    if n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数")
    return n.quantize(ONE, rounding=ROUND_HALF_UP) if n else ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("字段必须恰为 " + ", ".join(keys))


def policy(obj):
    fields(obj, RULES)
    result = {}
    for key in RULES:
        if key.endswith("_pct"):
            low = ZERO if key == "growth_pct" else D("0.000001")
            result[key] = number(obj[key], key, low, HUNDRED)
        else:
            high = D("366") if key.endswith("_days") else LIMIT
            result[key] = number(obj[key], key, ONE, high)
    return result


def aggregate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("batches 必须为非空数组")
    seen = set()
    days = {}
    previous = None
    for i, row in enumerate(rows, 1):
        fields(row, ("id", "date") + COUNTS)
        name, stamp = row["id"], row["date"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
            raise ValueError(f"批次 {i} 的 id 无效")
        if name in seen:
            raise ValueError(f"批次 {i} 的 id 重复")
        seen.add(name)
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
            raise ValueError(f"批次 {i} 日期格式无效")
        current = date.fromisoformat(stamp)
        if previous and not timedelta(0) <= current - previous <= DAY:
            raise ValueError(f"批次 {i} 日期逆序或缺日")
        previous = current
        v = {k: number(row[k], k) for k in COUNTS}
        v["delivered"] = v["sent"] - v["hard"] - v["soft"]
        v["eligible"] = v["delivered"] - v["excluded"]
        if v["complaints"] > v["eligible"]:
            raise ValueError(f"批次 {i} 退信、排除量或投诉量超限")
        if current not in days:
            days[current] = dict.fromkeys(TOTALS, ZERO)
        for k in TOTALS:
            days[current][k] += v[k]
    return days


def metric(events, base, minimum, threshold):
    if base < minimum:
        return dict(rate_pct=None, status="WARNING")
    # Compare exact products before rounding the displayed percentage.
    scaled = events * HUNDRED
    level = "CRITICAL" if scaled >= threshold * base else "OK"
    rate = (scaled / base).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return dict(rate_pct=format(rate, "f"), status=level)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("policy", "batches"))
        p = policy(data["policy"])
        days = aggregate(data["batches"])
        window = deque()
        sums = dict.fromkeys(("sent", "hard", "eligible", "complaints"), ZERO)
        daily = []
        remaining = ZERO
        for day, totals in days.items():
            window.append(totals)
            expired = window.popleft() if D(len(window)) > p["window_days"] else None
            for k in sums:
                sums[k] += totals[k]
                if expired:
                    sums[k] -= expired[k]
            hard = metric(sums["hard"], sums["sent"], p["min_sent"], p["hard_pause_pct"])
            complaint = metric(sums["complaints"], sums["eligible"], p["min_eligible"],
                               p["complaint_pause_pct"])
            states = (hard["status"], complaint["status"])
            if "CRITICAL" in states:
                remaining = p["pause_days"]
            else:
                remaining = max(ZERO, remaining - ONE)
            if remaining:
                status, action, volume = "CRITICAL", "PAUSE", ZERO
            elif "WARNING" in states:
                status, action, volume = "WARNING", "HOLD", totals["sent"]
            else:
                status, action = "OK", "RAMP"
                volume = (totals["sent"] * (ONE + p["growth_pct"] / HUNDRED)).quantize(
                    ONE, rounding=ROUND_HALF_UP)
            daily.append(dict(date=day.isoformat(), **totals,
                              rolling=dict(**sums, hard_bounce=hard, complaint=complaint),
                              pause_remaining=remaining, status=status, action=action,
                              next_volume=min(volume, p["daily_cap"])))
        return dict(title=TITLE, policy_tag=TAG, disclaimer=NOTICE, policy=p, daily=daily,
                    next_date=(day + DAY).isoformat(), next_volume=daily[-1]["next_volume"],
                    status=daily[-1]["status"])


def demo():
    return dict(policy=dict(window_days=2, min_sent=100, min_eligible=100,
                            hard_pause_pct=2, complaint_pause_pct="0.3",
                            growth_pct=20, daily_cap=500, pause_days=2),
                batches=[dict(id="A", date="2026-01-01", sent=80, hard=0, soft=1,
                              excluded=0, complaints=0),
                         dict(id="B", date="2026-01-02", sent=80, hard=1, soft=0,
                              excluded=2, complaints=0),
                         dict(id="C", date="2026-01-03", sent=96, hard=4, soft=1,
                              excluded=1, complaints=1)])


def fixed(n):
    return format(n, "f")


def markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 次日建议 · {r['status']}", "",
             f"{r['next_date']} 最多发送 **{r['next_volume']}** 封。", "",
             f"## 规则与阈值（{TAG}）", "",
             f"滚动 {p['window_days']} 日。发送至少 {p['min_sent']} 封，硬退信率达到 "
             f"{fixed(p['hard_pause_pct'])}% 暂停。可评估投递至少 {p['min_eligible']} 封，"
             f"投诉率达到 {fixed(p['complaint_pause_pct'])}% 暂停。",
             f"暂停 {p['pause_days']} 日，样本不足时维持当日量，正常增长 "
             f"{fixed(p['growth_pct'])}%，每日上限 {p['daily_cap']} 封。", "",
             "## 每日重建", "", "|日期|发送|硬退|软退|排除|投诉|投递|可评估|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["daily"]:
        lines.append("|" + "|".join(str(row[k]) for k in ("date",) + TOTALS) + "|")
    lines += ["", "## 滚动预警与次日安排", "",
              "|截至|硬退/发送|硬退信率|投诉/可评估|投诉率|剩余暂停日|次日动作|次日上限|",
              "|---|---:|---|---:|---|---:|---|---:|"]

    def show(m):
        return "样本不足 WARNING" if m["rate_pct"] is None else f"{m['rate_pct']}% {m['status']}"

    actions = {"PAUSE": "暂停", "HOLD": "维持", "RAMP": "按规则增长"}
    for row in r["daily"]:
        w = row["rolling"]
        lines.append(f"|{row['date']}|{w['hard']}/{w['sent']}|{show(w['hard_bounce'])}|"
                     f"{w['complaints']}/{w['eligible']}|{show(w['complaint'])}|"
                     f"{row['pause_remaining']}|{actions[row['action']]}|{row['next_volume']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="本地 UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="任一日严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
              if args.format == "json" else markdown(report))
    except (ValueError, OSError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(d["status"] == "CRITICAL" for d in report["daily"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
