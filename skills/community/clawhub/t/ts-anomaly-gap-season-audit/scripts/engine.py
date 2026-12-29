#!/usr/bin/env python3
"""单序列 UTC 采样、稳健离群点与同期偏移审计。"""

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "业务与运维时间序列缺失时间戳断档、季节性基线偏离与 IQR/MAD 异常点确定性审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，不构成最终审计结论，须人工复核。"
DEFAULTS = dict(flat_points=5, drift_points=3, band_pct="20", iqr_k="1.5", z_limit="3.5")
STEPS = {k: timedelta(minutes=m) for k, m in
         (("1m", 1), ("5m", 5), ("1h", 60), ("1d", 1440))}
LABELS = dict(GAP="缺失采样", OFF_GRID="偏离采样网格", DUPLICATE="重复时点",
              CONFLICT="同刻异值", OUT_OF_ORDER="到达顺序倒退", FLATLINE="持续恒值",
              OUTLIER="稳健离群点", DRIFT="同期持续偏移")
ZERO = D(0)


def fmt(x):
    if x is None:
        return None
    if not x:
        return "0"
    s = format(x, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，允许字段 " + ", ".join([*required, *optional]))


def number(x, key):
    if isinstance(x, bool) or not isinstance(x, (int, str, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(x, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,12})?", x):
        raise ValueError(f"{key} 十进制格式错误")
    n = D(x)
    if not n.is_finite() or abs(n) > D("1000000000000000") or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 超出数值或精度范围")
    return n or ZERO


def parameters(obj):
    fields(obj, (), DEFAULTS)
    p = {**DEFAULTS, **obj}
    for k in ("flat_points", "drift_points"):
        if type(p[k]) is not int or not 2 <= p[k] <= 100000:
            raise ValueError(f"{k} 须为 2 至 100000 的整数")
    for k in ("band_pct", "iqr_k", "z_limit"):
        p[k] = number(p[k], k)
        if p[k] < ZERO or (k != "band_pct" and not p[k]):
            raise ValueError(f"{k} 超出策略范围")
    return p


def stamp(t):
    return t.isoformat() + "Z"


def timestamp(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:00Z", s):
        raise ValueError("时间戳须为 UTC 整分钟 YYYY-MM-DDTHH:MM:00Z")
    return datetime.fromisoformat(s[:-1])


def previous_slot(t, season):
    try:
        if season in ("day", "week"):
            return t - timedelta(days=1 if season == "day" else 7)
        if season == "year":
            return t.replace(year=t.year - 1)
        return t.replace(month=t.month - 1) if t.month > 1 else t.replace(year=t.year - 1, month=12)
    except (ValueError, OverflowError):
        return None  # 上期没有该日，不向月末靠拢


def median(ordered):
    n = len(ordered)
    return (ordered[(n - 1) // 2] + ordered[n // 2]) / D(2)


def robust(values, k):
    xs = sorted(values)
    stats = dict.fromkeys(("median", "mad", "q1", "q3", "iqr", "lower", "upper"))
    if xs:
        mid = median(xs)
        stats.update(median=mid, mad=median(sorted(abs(x - mid) for x in xs)))
    if len(xs) >= 4:
        half = len(xs) // 2
        a, b = median(xs[:half]), median(xs[-half:])
        width = b - a
        stats.update(q1=a, q3=b, iqr=width, lower=a - k * width, upper=b + k * width)
    return stats


def timeline(rows, start, end, step, alerts):
    seen = set()
    slots = {}
    conflicts = set()
    last = None
    for row in rows:
        fields(row, ("id", "ts", "value"))
        rid = row["id"]
        if not isinstance(rid, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,63}", rid) or rid in seen:
            raise ValueError("记录 id 无效或重复")
        seen.add(rid)
        t, x = timestamp(row["ts"]), number(row["value"], "value")
        if not start <= t <= end:
            raise ValueError("记录超出审计区间")

        def issue(code):
            alerts.append(dict(level="CRITICAL" if code == "CONFLICT" else "WARN",
                               code=code, ts=stamp(t), id=rid))

        if last is not None and t < last:
            issue("OUT_OF_ORDER")
        last = t
        if (t - start) % step:
            issue("OFF_GRID")
        if t in slots:
            if slots[t] != x:
                conflicts.add(t)
                issue("CONFLICT")
            else:
                issue("DUPLICATE")
        else:
            slots[t] = x

    grid = sorted(t for t in slots if not (t - start) % step)
    missing = 0
    cursor = 0
    for t in [*grid, None]:
        pos = (t - start) // step if t else (end - start) // step + 1
        if pos > cursor:
            alerts.append(dict(level="WARN", code="GAP", start=stamp(start + cursor * step),
                               end=stamp(start + (pos - 1) * step), count=pos - cursor))
            missing += pos - cursor
        cursor = pos + 1
    return {t: slots[t] for t in grid if t not in conflicts}, missing


def audit(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 80, ROUND_HALF_UP
        return calculate(data)


def calculate(data):
    fields(data, ("start", "end", "cadence", "records"), ("season", "policy"))
    cadence, season = data["cadence"], data.get("season", "week")
    if cadence not in tuple(STEPS) or season not in ("day", "week", "month", "year"):
        raise ValueError("cadence 或 season 无效")
    step = STEPS[cadence]
    start, end = timestamp(data["start"]), timestamp(data["end"])
    if end < start or (end - start) % step:
        raise ValueError("区间倒置或终点未对齐")
    rows = data["records"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("records 须含 1 至 100000 条记录")
    p = parameters(data.get("policy", {}))
    alerts = []
    points, missing = timeline(rows, start, end, step, alerts)
    s = robust(points.values(), p["iqr_k"])
    episodes = []
    flat, drift = [], []
    matched = 0

    def flush(run, code, minimum):
        if len(run) >= minimum:
            peak, delta = max(run, key=lambda pair: abs(pair[1]))
            episodes.append(dict(level="CRITICAL" if code == "FLATLINE" else "WARN",
                                 code=code, start=stamp(run[0][0]), end=stamp(run[-1][0]),
                                 count=len(run), peak_ts=stamp(peak), peak_value=fmt(points[peak]),
                                 peak_delta=fmt(delta)))
        run.clear()

    for t, x in points.items():
        if flat and (t - flat[-1][0] != step or x != points[flat[-1][0]]):
            flush(flat, "FLATLINE", p["flat_points"])
        flat.append((t, x - s["median"]))
        if len(points) >= 4:
            methods = []
            if x < s["lower"] or x > s["upper"]:
                methods.append("IQR")
            numerator = D("0.6745") * (x - s["median"])
            if s["mad"] and abs(numerator) > p["z_limit"] * s["mad"]:
                methods.append("MAD")
            if methods:
                z = numerator / s["mad"] if s["mad"] else None
                alerts.append(dict(level="WARN", code="OUTLIER", ts=stamp(t), value=fmt(x),
                                   methods=methods, modified_z=fmt(z.quantize(D("0.000001"))) if z is not None else None))

        base = points.get(previous_slot(t, season))
        if base is not None:
            matched += 1
        delta = x - base if base is not None else ZERO
        outside = base is not None and abs(delta) * D(100) > abs(base) * p["band_pct"]
        if drift and (not outside or t - drift[-1][0] != step or (delta > ZERO) != (drift[-1][1] > ZERO)):
            flush(drift, "DRIFT", p["drift_points"])
        if outside:
            drift.append((t, delta))
    flush(flat, "FLATLINE", p["flat_points"])
    flush(drift, "DRIFT", p["drift_points"])
    episodes.sort(key=lambda e: (e["start"], e["code"]))
    critical = any(a["level"] == "CRITICAL" for a in alerts + episodes)
    return dict(title=TITLE, policy_tag=POLICY, disclaimer=NOTICE,
                policy={k: fmt(v) if isinstance(v, D) else v for k, v in p.items()},
                start=stamp(start), end=stamp(end), cadence=cadence, season=season,
                expected=(end - start) // step + 1, received=len(rows), usable=len(points),
                missing=missing, matched=matched, stats={k: fmt(v) for k, v in s.items()},
                alerts=alerts, episodes=episodes, critical=critical)


def demo():
    start = datetime(2026, 1, 1)
    values = [98, 100, 102, 99, 101, 100, 103, 97, 100, 101, 98, 102,
              100, 99, 103, 101, 98, 102, 100, 99, 101, 100, 98, 102,
              135, 140, 180, 0, 0, 0, 0, 0]
    rows = [dict(id=f"r{i}", ts=stamp(start + timedelta(hours=i)), value=x)
            for i, x in enumerate(values) if i != 10]
    return dict(start=stamp(start), end=rows[-1]["ts"], cadence="1h", season="day", records=rows)


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"策略阈值均为{POLICY}。", "",
             "，".join(f"{k}={v}" for k, v in r["policy"].items()), "",
             "## 时间轴", "", f"{r['start']} 至 {r['end']}，步长 {r['cadence']}，同期 {r['season']}。",
             f"应采 {r['expected']}，收到 {r['received']}，可用 {r['usable']}，缺失 {r['missing']}，"
             f"同期匹配 {r['matched']}。严重告警：{'有' if r['critical'] else '无'}。",
             "", "## 稳健统计", "", "，".join(f"{k}={v if v is not None else '不可用'}"
                                             for k, v in r["stats"].items())]
    for title, key in (("采样与离群告警", "alerts"), ("连续异常区间", "episodes")):
        lines.extend(["", f"## {title}", ""])
        if not r[key]:
            lines.append("无。")
        for a in r[key]:
            detail = "，".join(f"{k}={','.join(v) if isinstance(v, list) else v if v is not None else '不可用'}"
                              for k, v in a.items() if k not in ("level", "code"))
            lines.append(f"- **{a['level']}** {LABELS[a['code']]} {a['code']}　{detail}")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不接受指数或非有限数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="有严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_constant=decimal_token, object_pairs_hook=unique)
        report = audit(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and report["critical"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
