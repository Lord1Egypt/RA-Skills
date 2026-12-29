#!/usr/bin/env python3
"""时间序列变点检测与过程均值漂移审计器。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import (Decimal as D, DecimalException, ROUND_CEILING, ROUND_FLOOR,
                     ROUND_HALF_UP, getcontext, localcontext)
from functools import lru_cache
from pathlib import Path

TITLE = "时间序列变点检测（CUSUM 累积和 / EWMA 指数加权移动平均）与过程均值漂移审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅供辅助分析，不构成最终审计结论。起点为统计估计，漂移法 ARL 忽略随机波动。"
DEFAULTS = {"k": "0.5", "h": "5", "lambda": "0.2", "L": "3"}
ZERO, ONE = D(0), D(1)


def number(v):
    if isinstance(v, bool) or not isinstance(v, (int, str, D)):
        raise ValueError("须为普通十进制数")
    if isinstance(v, D):
        if not v.is_finite() or not -12 <= v.as_tuple().exponent <= 0 or v.adjusted() >= 18:
            raise ValueError("十进制数超出范围")
        return v or ZERO
    token = str(v)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", token):
        raise ValueError("十进制格式无效，最多18位整数、12位小数，禁止指数或非有限数")
    return D(token) or ZERO


def fmt(n):
    # Bound fixed-point output for long EWMA tails decaying toward zero.
    if n.adjusted() < -96:
        n = n.quantize(D("1e-96"), rounding=ROUND_HALF_UP)
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_int=number,
                      parse_float=number, parse_constant=number)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(sorted(required)))


def observations(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("series 需要 1 至 100000 个样本")
    seen = set()
    previous = ""
    for row in rows:
        fields(row, {"id", "timestamp", "value"})
        key, ts = row["id"], row["timestamp"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,64}", key) or key in seen:
            raise ValueError("id 非法或重复")
        seen.add(key)
        if not isinstance(ts, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", ts):
            raise ValueError("timestamp 须为 UTC 秒级时间")
        datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
        if ts <= previous:
            raise ValueError("timestamp 须严格递增")
        previous = ts
        yield key, ts, number(row["value"])


def segment(points, mu, allowance, interval):
    total = up = down = ZERO
    completed = elapsed = run = 0
    for _, _, x in points:
        total += x
        run += 1
        up = max(ZERO, up + x - mu - allowance)
        down = max(ZERO, down + mu - x - allowance)
        if max(up, down) > interval:
            completed += 1
            elapsed += run
            run = 0
            up = down = ZERO
    count = D(len(points))
    # Strict crossing. Work with totals to avoid rounding the segment mean.
    drift = abs(total - count * mu) - allowance * count
    proxy = (interval * count) // drift + ONE if drift > ZERO else None
    empirical = D(elapsed) / D(completed) if completed else None
    return dict(start=points[0][1], end=points[-1][1], count=len(points),
                mean=total / count, completed_runs=completed, censored_count=run,
                empirical_arl=empirical, drift_arl=proxy)


def regimes(points, split, mu, sigma, allowance, interval):
    def summarize(part):
        return segment(part, mu, allowance, interval) if part else None

    pre = summarize(points[:split])
    post = summarize(points[split:]) if split is not None else None
    shift = impact = None
    if pre and post:
        a, b = D(pre["count"]), D(post["count"])
        before = sum((x for _, _, x in points[:split]), ZERO)
        after = sum((x for _, _, x in points[split:]), ZERO)
        shift = (after * a - before * b) / (a * b * sigma)
        if pre["drift_arl"] is not None and post["drift_arl"] is not None:
            impact = post["drift_arl"] - pre["drift_arl"]
    return dict(pre=pre, post=post, shift_sigma=shift,
                magnitude_sigma=abs(shift) if shift is not None else None,
                drift_arl_delta=impact)


def exact_ewma_breach(points, n, mu, decay, span, sign, anchors):
    """Resolve overlapping bounds by clearing all rational denominators."""
    a, b = decay.as_integer_ratio()
    # Inputs have at most 12 decimal places, and span = L*sigma has at most 24.
    scale = 10 ** 24
    limit = int(span * scale)

    @lru_cache(maxsize=None)
    def powers(k):
        return a ** k, b ** k

    def weighted(left, right):
        # Numerator of the centered EWMA over this block, starting from zero,
        # in units of 1 / (scale * b**block_length). Combine blocks in balance.
        if right - left == 1:
            return (b - a) * int((points[left][2] - mu) * scale)
        mid = (left + right) // 2
        return (weighted(left, mid) * powers(right - mid)[0]
                + weighted(mid, right) * powers(mid - left)[1])

    # Reuse a previous proof on the same side if the intervening block
    # preserves it. This avoids rescanning long periodic traces at the limit.
    factor = (b - a) * limit * limit
    if sign in anchors:
        start, outside = anchors[sign]
        y = sign * weighted(start, n)
        ak, bk = powers(n - start)
        # Compare the block's contribution with (1 - q**k) times the
        # asymptotic width W. As for a single step, the new width is at
        # least q**k * old_width + (1 - q**k) * W.
        diff = (b + a) * y * y - factor * (bk - ak) ** 2
        if (outside and decay and y >= 0 and diff >= 0) or (not outside and (y <= 0 or diff <= 0)):
            anchors[sign] = n, outside
            return outside

    y = weighted(0, n)
    an, bn = powers(n)
    square = (b + a) * y * y
    outside = square > factor * (bn - an) * (bn + an)
    # A breach below W may cease even if the next block averages exactly W.
    if not outside or square >= factor * bn * bn:
        anchors[sign] = n, outside
    return outside


def ewma_directions(points, mu, lam, span):
    """Enclose the centered statistic and squared width independently of display."""
    floor, ceiling = getcontext().copy(), getcontext().copy()
    floor.rounding, ceiling.rounding = ROUND_FLOOR, ROUND_CEILING
    q = ONE - lam
    q2 = q * q
    # lambda*span fits in 72 digits, but its square may need 144.
    step = lam * span
    step_lo, step_hi = floor.multiply(step, step), ceiling.multiply(step, step)
    asymptotic_lo = floor.multiply(lam, floor.multiply(span, span))
    asymptotic_hi = ceiling.multiply(lam, ceiling.multiply(span, span))
    lo = hi = width_lo = width_hi = ZERO
    inside = True
    anchors = {}
    for n, (_, _, x) in enumerate(points, 1):
        delta = x - mu
        increment = lam * delta
        lo = q.fma(lo, increment, context=floor)
        hi = q.fma(hi, increment, context=ceiling)
        width_lo = q2.fma(width_lo, step_lo, context=floor)
        width_hi = q2.fma(width_hi, step_hi, context=ceiling)
        far = max(-lo, hi)
        near = max(lo, -hi, ZERO)
        sign = 1 if lo > ZERO else -1
        if ceiling.multiply(far, far) <= width_lo:
            inside = True
        elif floor.multiply(near, near) > width_hi:
            inside = False
        elif q and floor.multiply(ONE + q, floor.multiply(near, near)) >= asymptotic_hi:
            # For q > 0 the finite-time width is strictly below its limit.
            inside = False
        elif inside and (ONE + q) * delta ** 2 <= asymptotic_lo:
            # For asymptotic width W, width_n >= q*width_prev + lambda*W
            # (weighted RMS >= weighted mean). This also handles long plateaus.
            inside = True
        else:
            inside = not exact_ewma_breach(points, n, mu, q, span, sign, anchors)
        yield 0 if inside else sign


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, {"mu_0", "sigma", "series"}, DEFAULTS)
        mu, sigma = number(data["mu_0"]), number(data["sigma"])
        p = {key: number(data.get(key, v)) for key, v in DEFAULTS.items()}
        lam = p["lambda"]
        if sigma <= ZERO or p["k"] < ZERO or min(p["h"], p["L"]) <= ZERO or not ZERO < lam <= ONE:
            raise ValueError("要求 sigma,h,L > 0，k ≥ 0，0 < lambda ≤ 1")
        allowance, interval = p["k"] * sigma, p["h"] * sigma
        points = list(observations(data["series"]))
        trace, alerts = [], []
        up = down = variance = centered = ZERO
        decay = ONE - lam
        span = p["L"] * sigma
        directions = ewma_directions(points, mu, lam, span)
        # Carry guard digits through the report recurrences so a plateau
        # doesn't freeze several units away from its correctly rounded value.
        guard = ctx.copy()
        guard.prec = 128
        lam2, decay2 = lam * lam, decay * decay
        split = None
        active = set()
        up_start = down_start = 0
        for i, ((key, ts, x), direction) in enumerate(zip(points, directions, strict=True)):
            if not up:
                up_start = i
            if not down:
                down_start = i
            up = max(ZERO, up + x - mu - allowance)
            down = max(ZERO, down + mu - x - allowance)
            centered = guard.fma(decay, centered, lam * (x - mu))
            z = mu + centered
            variance = guard.fma(decay2, variance, lam2)
            # Retain the original sqrt precision for exact short recurrences.
            root_context = ctx if variance == +variance else guard
            width = span * variance.sqrt(context=root_context)
            lower, upper = mu - width, mu + width
            flags = []
            for code, breach, start in (
                    ("CUSUM_UP", up > interval, up_start),
                    ("CUSUM_DOWN", down > interval, down_start),
                    ("EWMA_UP", direction > 0, None),
                    ("EWMA_DOWN", direction < 0, None)):
                if not breach:
                    active.discard(code)
                    continue
                flags.append(code)
                if code in active:
                    continue
                active.add(code)
                if start is not None and split is None:
                    split = start
                alerts.append(dict(level="CRITICAL", code=code, id=key, timestamp=ts,
                                   onset=points[start][1] if start is not None else None,
                                   run_length=i - start + 1 if start is not None else None))
            trace.append(dict(id=key, timestamp=ts, value=x, c_plus=up, c_minus=down,
                              z=z, lcl=lower, ucl=upper, flags=flags))
        return dict(policy=POLICY, disclaimer=NOTE, status="CRITICAL" if alerts else "OK",
                    parameters=dict(p, mu_0=mu, sigma=sigma, K=allowance, H=interval),
                    alerts=alerts, regimes=regimes(points, split, mu, sigma, allowance, interval),
                    trace=trace)


def render_markdown(r):
    def show(v):
        if v is None:
            return "—"
        if isinstance(v, D):
            with localcontext() as ctx:
                ctx.prec = 96
                rounded = v.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
                return fmt(rounded) if rounded else fmt(v)
        return str(v)

    def line(*values):
        return "|" + "|".join(map(show, values)) + "|"

    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 控制参数（{r['policy']}）", "",
             "，".join(f"\x60{k}\x60 = {fmt(v)}" for k, v in r["parameters"].items()),
             "", f"## 报警记录（{r['status']}）", ""]
    for a in r["alerts"]:
        lines.append(f"- **CRITICAL** {a['code']} 于 {a['timestamp']}（\x60{a['id']}\x60），"
                     f"估计起点 {show(a['onset'])}，含起点运行长度 {show(a['run_length'])}。")
    if not r["alerts"]:
        lines.append("无越界信号。")
    g = r["regimes"]
    lines += ["", "## 首次 CUSUM 变点分段", "",
              "|区间|起点|终点|样本数|均值|完整运行数|尾段样本数|经验 ARL|漂移法 ARL|",
              "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for name, label in (("pre", "变前"), ("post", "变后")):
        if g[name]:
            lines.append(line(label, *g[name].values()))
    lines += ["", f"均值变化 {show(g['shift_sigma'])} σ，幅度 {show(g['magnitude_sigma'])} σ，"
              f"漂移法 ARL 差值 {show(g['drift_arl_delta'])}。破折号表示不可估或不适用。",
              "", "## 逐点监测", "", "|标识|时间|观测|C+|C−|Z|下限|上限|越界|",
              "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for t in r["trace"]:
        lines.append(line(f"\x60{t['id']}\x60", t["timestamp"], t["value"], t["c_plus"],
                          t["c_minus"], t["z"], t["lcl"], t["ucl"], ", ".join(t["flags"])))
    return "\n".join(lines)


def demo():
    return dict(mu_0=100, sigma=2, series=[
        dict(id=f"S{i}", timestamp=f"2025-01-01T00:{i:02}:00Z", value=x)
        for i, x in enumerate([99, 101, 100, 103, 103, 103, 103, 103, 103, 104])])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="越界返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=fmt, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
