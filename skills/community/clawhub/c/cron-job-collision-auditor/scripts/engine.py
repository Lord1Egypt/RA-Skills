#!/usr/bin/env python3
"""离线 Cron 排程与恢复负载审计。"""
import argparse
import json
import re
import sys
from bisect import bisect_right
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from graphlib import TopologicalSorter
from pathlib import Path

TITLE = "分布式 Cron / 批处理调度窗口重叠检测、峰值资源争抢与超时追赶雪崩审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作调度规划辅助工具，模拟结果不代表实际运行记录或最终审计结论。"
RES = ("cpu", "ram_gib", "db_slots")
METRICS = ("concurrency", *RES)
ZERO = D(0)
DAY = 1440


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, low=0, high=1000000000, integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if (not n.is_finite() or not D(low) <= n <= D(high) or n.as_tuple().exponent < -6
            or (integer and n != n.to_integral_value())):
        raise ValueError(f"{key} 范围或精度无效")
    return n.quantize(D(1), rounding=ROUND_HALF_UP) if integer and n else n or ZERO


def resources(obj, low):
    fields(obj, " ".join(RES))
    values = {k: number(obj[k], k, integer=k == "db_slots") for k in RES}
    if low and not all(values.values()):
        raise ValueError("配额必须大于零")
    return values


def cron_field(token, low, high):
    values = set()
    for item in token.split(","):
        match = re.fullmatch(r"(\*|[0-9]{1,2})(?:-([0-9]{1,2}))?(?:/([0-9]{1,2}))?", item)
        if not match:
            raise ValueError("cron 字段语法错误")
        first, last, step = match.groups()
        if first == "*" and last or first != "*" and step and not last:
            raise ValueError("cron 步长仅用于星号或区间")
        start = low if first == "*" else int(first)
        stop = high if first == "*" else int(last or first)
        stride = int(step or 1)
        if not low <= start <= stop <= high or not 1 <= stride <= high - low + 1:
            raise ValueError("cron 越界、倒序或步长无效")
        values.update(range(start, stop + 1, stride))
    return values


def expand(expr, dates):
    if not isinstance(expr, str) or len(expr) > 512:
        raise ValueError("cron 必须为不超过 512 字符的字符串")
    tokens = re.split(r"[ \t]+", expr.strip(" \t"))
    if len(tokens) != 5:
        raise ValueError("cron 必须为五段")
    minutes, hours, dom, months, dow = [
        cron_field(t, *bounds) for t, bounds in
        zip(tokens, [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)])
    ]
    dow = {v % 7 for v in dow}
    use_and = tokens[2].startswith("*") or tokens[4].startswith("*")
    times = sorted(h * 60 + m for h in hours for m in minutes)
    for i, day in enumerate(dates):
        a, b = day.day in dom, day.isoweekday() % 7 in dow
        if day.month in months and ((a and b) if use_and else (a or b)):
            yield from (i * DAY + t for t in times)


def window(obj, size):
    fields(obj, "start_min end_min")
    start = number(obj["start_min"], "start_min", 0, size, True)
    end = number(obj["end_min"], "end_min", 0, size, True)
    if start >= end:
        raise ValueError("窗口须严格递增")
    return int(start), int(end)


def sequence(value, key, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= 100:
        raise ValueError(f"{key} 须为 {minimum} 至 100 项的数组")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,47}", value):
        raise ValueError("任务标识无效")
    return value


def prepare(rows, dates, size):
    jobs = {}
    for row in sequence(rows, "jobs", 1):
        fields(row, "id cron expected_duration_min demand", "locked depends_on")
        name = identifier(row["id"])
        locked = row.get("locked", False)
        if name in jobs or type(locked) is not bool:
            raise ValueError("任务重复或 locked 非布尔")
        deps = [identifier(x) for x in sequence(row.get("depends_on", []), "depends_on")]
        if len(set(deps)) != len(deps):
            raise ValueError("重复依赖")
        duration = number(row["expected_duration_min"], "expected_duration_min", 1, 10080, True)
        fires = []
        gap = None
        for minute in expand(row["cron"], dates):
            if fires:
                delta = D(minute) - D(fires[-1])
                gap = delta if gap is None else min(gap, delta)
            if minute >= size:
                break
            fires.append(minute)
        jobs[name] = dict(fires=fires, gap=gap, duration=duration, locked=locked,
                          deps=deps, demand=resources(row["demand"], 0))
    graph = {name: j["deps"] for name, j in jobs.items()}
    if any(p not in jobs for parents in graph.values() for p in parents):
        raise ValueError("未知依赖")
    TopologicalSorter(graph).prepare()
    return jobs


def dependencies(jobs, alerts):
    for name, job in jobs.items():
        for parent in job["deps"]:
            upstream = jobs[parent]
            starts = upstream["starts"]
            warned = False
            for t in job["starts"]:
                # 优先匹配当日最近一轮，当天尚未启动则检查当日首轮。
                i = bisect_right(starts, t)
                if i and starts[i - 1] // DAY == t // DAY:
                    p = starts[i - 1]
                elif i < len(starts) and starts[i] // DAY == t // DAY:
                    p = starts[i]
                elif i:
                    p = starts[i - 1]
                else:
                    if warned:
                        continue
                    warned = True
                    alerts.append(alert("NO_PARENT", f"{name} 在第 {t} 分钟缺少 {parent} 的前序记录", "WARNING"))
                    continue
                finish = D(p) + upstream["duration"]
                if D(t) < finish:
                    alerts.append(alert("INVERSION", f"{name} 第 {t} 分钟启动，{parent} 第 {finish:f} 分钟才完成"))
                    break


def alert(code, message, level="CRITICAL"):
    return dict(level=level, code=code, message=message)


def simulate(jobs, quota, protected, outage, alerts):
    size = len(protected)
    changes = [[ZERO] * len(METRICS) for _ in range(size + 1)]
    missed = work = pending = ZERO
    label = "恢复" if outage else "常规"
    details = {}
    for name, job in jobs.items():
        duration = job["duration"]
        busy = skipped = count = queued = ZERO
        starts = []
        for t in job["fires"]:
            start = D(t)
            if outage and outage[0] <= t < outage[1]:
                count += 1
                start = D(outage[1])
                if job["locked"]:
                    start = max(start, busy)
                if start >= size:
                    queued += 1
                    continue
            elif job["locked"] and start < busy:
                skipped += 1
                continue
            busy = start + duration
            starts.append(int(start))
            # 差分数组保留每份并发实例，结束分钟释放资源。
            begin, end = changes[int(start)], changes[min(int(busy), size)]
            for i, amount in enumerate((D(1), *job["demand"].values())):
                begin[i] += amount
                end[i] -= amount
        if not outage:
            job["starts"] = starts
        missed += count
        pending += queued
        work += count * duration
        details[name] = dict(started=D(len(starts)), skipped=skipped, missed=count, pending=queued)

    curve = []
    current = dict.fromkeys(METRICS, ZERO)
    peak = current.copy()
    hits = {}
    for t, diff in enumerate(changes[:-1]):
        for k, change in zip(METRICS, diff):
            current[k] += change
            peak[k] = max(peak[k], current[k])
        over = [k for k in RES if current[k] > quota[k]]
        blocked = protected[t] and bool(current["concurrency"])
        if not curve or any(diff) or blocked != curve[-1]["blackout"]:
            curve.append(dict(start_min=t, end_min=t + 1, **current, over=over, blackout=blocked))
        else:
            curve[-1]["end_min"] = t + 1
        for code in (["QUOTA"] if over else []) + (["BLACKOUT"] if blocked else []):
            hits.setdefault(code, t)
        if over and t % 60 == 0 and current["concurrency"] > 1:
            hits.setdefault("HOUR_PEAK", t)
    for code, t in hits.items():
        reason = {"QUOTA": "资源超额", "BLACKOUT": "占用保护窗口", "HOUR_PEAK": "整点并发超额"}[code]
        alerts.append(alert(code, f"{label}第 {t} 分钟首次{reason}"))
    if missed:
        alerts.append(alert("CATCH_UP", f"补跑 {missed:f} 次，积压 {work:f} 任务分钟，期末待启动 {pending:f} 次", "WARNING"))
    return dict(jobs=details, missed=missed, backlog_min=work, pending=pending, peak=peak, curve=curve)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "start_date horizon quota jobs", "blackouts outage")
        raw = data["start_date"]
        if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            raise ValueError("start_date 格式无效")
        day = date.fromisoformat(raw)
        horizon = data["horizon"]
        if horizon not in ("24h", "7d"):
            raise ValueError("horizon 仅限 24h 或 7d")
        days = 1 if horizon == "24h" else 7
        size = days * DAY
        dates = [day + timedelta(days=i) for i in range(days + 7)]
        quota = resources(data["quota"], 1)
        protected = [False] * size
        for item in sequence(data.get("blackouts", []), "blackouts"):
            start, end = window(item, size)
            protected[start:end] = [True] * (end - start)
        outage = window(data["outage"], size) if "outage" in data else None
        jobs = prepare(data["jobs"], dates, size)
        alerts = []
        calendar = {}
        for name, job in jobs.items():
            gap = job["gap"]
            calendar[name] = dict(fire_minutes=job["fires"], min_interval_min=gap,
                                  expected_duration_min=job["duration"], locked=job["locked"])
            if gap is not None and job["duration"] >= gap and not job["locked"]:
                alerts.append(alert("SELF_OVERLAP", f"{name} 耗时 {job['duration']:f} 分钟达到或超过最短间隔 {gap:f} 分钟"))
        baseline = simulate(jobs, quota, protected, None, alerts)
        dependencies(jobs, alerts)
        recovery = simulate(jobs, quota, protected, outage, alerts) if outage else None
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start_date=raw, horizon=horizon,
                    quota=quota, calendar=calendar, baseline=baseline, recovery=recovery, alerts=alerts)


def fixed(n):
    return format(n, "f") if n else "0"


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"从 {r['start_date']} 零点起 {r['horizon']}，时间按相对分钟表示。",
             "配额 " + "，".join(f"{k} {fixed(v)}" for k, v in r["quota"].items()), "",
             "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 触发计划", "", "|任务|次数|耗时（分）|最短间隔（分）|单实例锁|",
              "|---|---:|---:|---:|---|"]
    for name, j in r["calendar"].items():
        gap = j["min_interval_min"]
        lines.append(f"|{name}|{len(j['fire_minutes'])}|{j['expected_duration_min']:f}|"
                     f"{fixed(gap) if gap else '未知'}|{'是' if j['locked'] else '否'}|")
    for key, label in (("baseline", "常规"), ("recovery", "恢复")):
        s = r[key]
        if s:
            lines += ["", f"## {label}负载", "",
                      "各项峰值 " + "，".join(f"{k} {fixed(v)}" for k, v in s["peak"].items()),
                      "", "|任务|启动|锁跳过|漏调|待补跑|", "|---|---:|---:|---:|---:|"]
            for name, row in s["jobs"].items():
                lines.append(f"|{name}|" + "|".join(map(fixed, row.values())) + "|")
            lines += ["", "|冲突区间 [起,止)|并发|CPU|GiB|DB|超额项|保护冲突|",
                      "|---|---:|---:|---:|---:|---|---|"]
            for row in s["curve"]:
                if row["over"] or row["blackout"]:
                    lines.append(f"|[{row['start_min']},{row['end_min']})|"
                                 + "|".join(fixed(row[k]) for k in METRICS)
                                 + f"|{','.join(row['over']) or '-'}|{'是' if row['blackout'] else '否'}|")
    return "\n".join(lines)


def build_demo_data():
    unit = dict(cpu="1.5", ram_gib=2, db_slots=1)
    return dict(start_date="2026-01-05", horizon="24h", quota=dict(cpu=4, ram_gib=6, db_slots=3),
                blackouts=[dict(start_min=65, end_min=70)], outage=dict(start_min=0, end_min=60),
                jobs=[dict(id="extract", cron="*/15 0-1 * * *", expected_duration_min=20, demand=unit),
                      dict(id="merge", cron="0 1 * * *", expected_duration_min=10, demand=unit,
                           depends_on=["extract"]),
                      dict(id="archive", cron="30 3 * * *", expected_duration_min=5, demand=unit, locked=True)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数")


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
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        result = calculate(data)
    except (ValueError, OSError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, default=fixed)
          if args.format == "json" else render_markdown(result))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in result["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
