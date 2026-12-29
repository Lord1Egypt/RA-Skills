#!/usr/bin/env python3
"""离线 SOC 告警与处置审计。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SIEM / SOC 安全告警疲劳度、误报率、MTTD/MTTR SLA 与去重规则效能审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅作辅助工具，不构成最终审计结论。节省工时为情景估算。"
KINDS = ("TP", "FP", "BTP", "UNTRIAGED")
METRICS = ("MTTD", "MTTA", "MTTR")
TARGETS = {"Critical": (5, 10, 60), "High": (15, 30, 240),
           "Medium": (60, 120, 480), "Low": (240, 480, 1440)}
DEFAULTS = dict(cap=50, fp_pct=80, volume_pct=20, flood_count=5,
                window_minutes=5, minutes_per_fp=6)
ZERO, HUNDRED, MINUTE = D(0), D(100), D(60)


def fields(obj, required="", optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required or '无'}，可选 {optional or '无'}")


def number(v, key):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)) or not re.fullmatch(
            r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", str(v)):
        raise ValueError(f"{key} 需要普通十进制数，整数最多9位，小数最多6位")
    n = D(v)
    if n < ZERO or (key.endswith("_pct") and n > HUNDRED):
        raise ValueError(f"{key} 超出范围")
    if key in ("analysts", "raw_events", "flood_count"):
        if n != n.to_integral_value() or n < D(2 if key == "flood_count" else 1):
            raise ValueError(f"{key} 计数无效")
    if not n and key in ("cap", "window_minutes"):
        raise ValueError(f"{key} 必须为正")
    return n or ZERO


def identifier(v):
    if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", v):
        raise ValueError("标识符格式错误")
    return v


def timestamp(v):
    if not isinstance(v, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", v):
        raise ValueError("时间须为 UTC 整秒")
    return datetime.fromisoformat(v[:-1])


def seconds(end, start):
    delta = end - start
    return D(delta.days) * D(86400) + D(delta.seconds)


def fixed(n):
    return format(n or ZERO, "f")


def rounded(n):
    return fixed(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def policy(obj):
    fields(obj, optional=" ".join(DEFAULTS) + " sla")
    p = {k: number(obj.get(k, v), k) for k, v in DEFAULTS.items()}
    overrides = obj.get("sla", {})
    fields(overrides, optional=" ".join(TARGETS))
    p["sla"] = {}
    for tier, defaults in TARGETS.items():
        row = overrides.get(tier, {})
        fields(row, optional=" ".join(METRICS))
        targets = {k: number(row.get(k, v), k) for k, v in zip(METRICS, defaults)}
        if targets["MTTR"] < targets["MTTA"]:
            raise ValueError("MTTR 目标不得短于 MTTA")
        p["sla"][tier] = targets
    return p


def statistics(samples, target, pending, breaches):
    samples.sort()
    n = D(len(samples))
    result = dict(target=target, completed=n, pending=pending, breaches=breaches,
                  p50=None, p90=None, mean=None)
    if n:
        # 线性插值，位置从零起算。
        for key, fraction in (("p50", D("0.5")), ("p90", D("0.9"))):
            pos = (n - D(1)) * fraction
            i = int(pos)
            value = samples[i]
            if pos != D(i):
                value += (samples[i + 1] - value) * (pos - D(i))
            result[key] = rounded(value / MINUTE)
        result["mean"] = rounded(sum(samples, ZERO) / (n * MINUTE))
    return result


def peak_window(times, width):
    times.sort()
    left = 0
    peak = ZERO
    start = end = None
    for right, t in enumerate(times):
        while seconds(t, times[left]) > width:
            left += 1
        size = D(right) - D(left) + D(1)
        if size > peak:
            peak, start, end = size, times[left], t
    return peak, start, end


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "as_of shifts alerts", "policy")
    cutoff = timestamp(data["as_of"])
    p = policy(data.get("policy", {}))
    for key in ("shifts", "alerts"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 需要非空数组")
    shifts = {}
    for row in data["shifts"]:
        fields(row, "id start end analysts")
        sid = identifier(row["id"])
        start, end = timestamp(row["start"]), timestamp(row["end"])
        if sid in shifts or start >= end or seconds(end, start) > D(86400) or start > cutoff:
            raise ValueError("班次重复、区间无效或尚未开始")
        shifts[sid] = dict(id=sid, start=row["start"], end=row["end"],
                           analysts=number(row["analysts"], "analysts"), alerts=ZERO)
    findings = []

    def flag(code, subject, critical=False):
        findings.append(dict(level="CRITICAL" if critical else "WARNING",
                             code=code, subject=subject))

    ids, incidents = set(), set()
    counts = defaultdict(lambda: dict.fromkeys(KINDS, ZERO))
    groups = defaultdict(list)
    samples = defaultdict(list)
    pending, breaches = defaultdict(D), defaultdict(D)
    raw = ZERO
    for row in data["alerts"]:
        fields(row, "id rule incident shift severity verdict raw_events occurred detected ack resolved")
        aid, rule, incident, sid = (identifier(row[k]) for k in ("id", "rule", "incident", "shift"))
        tier, verdict = row["severity"], row["verdict"]
        if aid in ids or sid not in shifts or tier not in tuple(TARGETS) or verdict not in KINDS:
            raise ValueError(f"{aid} 告警重复、班次未知或分类错误")
        shift = shifts[sid]
        occurred, detected = timestamp(row["occurred"]), timestamp(row["detected"])
        ack, resolved = (timestamp(row[k]) if row[k] is not None else None
                         for k in ("ack", "resolved"))
        if not (shift["start"] <= row["detected"] < shift["end"]
                and occurred <= detected <= (ack or cutoff) <= (resolved or cutoff) <= cutoff):
            raise ValueError(f"{aid} 时间顺序或班次归属错误")
        if (ack is None and (resolved or verdict != "UNTRIAGED")) or (
                resolved and verdict == "UNTRIAGED"):
            raise ValueError(f"{aid} 处置状态冲突")
        ids.add(aid)
        incidents.add(incident)
        raw += number(row["raw_events"], "raw_events")
        counts[rule][verdict] += D(1)
        groups[rule, incident].append(detected)
        shift["alerts"] += D(1)
        for metric, start, end in zip(METRICS, (occurred, detected, detected),
                                      (detected, ack, resolved)):
            key = tier, metric
            elapsed = seconds(end or cutoff, start)
            if end is None:
                pending[key] += D(1)
            else:
                samples[key].append(elapsed)
            if elapsed > p["sla"][tier][metric] * MINUTE:
                breaches[key] += D(1)
                flag(metric + "_OVER", aid, tier == "Critical" and metric != "MTTD")

    total, distinct = D(len(ids)), D(len(incidents))
    for shift in shifts.values():
        shift["per_analyst"] = rounded(shift["alerts"] / shift["analysts"])
        if shift["alerts"] > p["cap"] * shift["analysts"]:
            flag("SATURATION", shift["id"], True)

    rules = []
    for rule, c in sorted(counts.items()):
        size = sum(c.values(), ZERO)
        rates = {k: rounded(v * HUNDRED / size) for k, v in c.items()}
        rules.append(dict(rule=rule, alerts=size, counts=c, rates_pct=rates,
                          volume_pct=rounded(size * HUNDRED / total)))
        if c["FP"] * HUNDRED > p["fp_pct"] * size:
            flag("HIGH_FP", rule)
        if size * D(len(counts)) > total and size * HUNDRED > p["volume_pct"] * total:
            flag("HIGH_VOLUME", rule)

    fp_total = sum((c["FP"] for c in counts.values()), ZERO)
    cumulative = ZERO
    top = []
    for rule in sorted(counts, key=lambda k: (-counts[k]["FP"], k))[:10]:
        fp = counts[rule]["FP"]
        if not fp:
            break
        cumulative += fp
        top.append(dict(rule=rule, fp=fp, share_pct=rounded(fp * HUNDRED / fp_total),
                        cumulative_pct=rounded(cumulative * HUNDRED / fp_total),
                        hours=rounded(fp * p["minutes_per_fp"] / MINUTE)))

    floods = []
    for (rule, incident), times in sorted(groups.items()):
        peak, start, end = peak_window(times, p["window_minutes"] * MINUTE)
        if peak >= p["flood_count"]:
            floods.append(dict(rule=rule, incident=incident, peak=peak,
                               start=start.isoformat() + "Z", end=end.isoformat() + "Z"))
            flag("FLOOD", rule + "/" + incident)
    sla = {}
    for tier in TARGETS:
        sla[tier] = {}
        for metric in METRICS:
            key = tier, metric
            sla[tier][metric] = statistics(samples[key], p["sla"][tier][metric],
                                           pending[key], breaches[key])
    return dict(title=TITLE, disclaimer=NOTE, policy_tag=TAG, policy=p, as_of=data["as_of"],
                summary=dict(raw_events=raw, alerts=total, incidents=distinct,
                             compression=rounded(raw / distinct),
                             reduction_pct=rounded((raw - distinct) * HUNDRED / raw),
                             reclaimable_hours=rounded(cumulative * p["minutes_per_fp"] / MINUTE)),
                shifts=list(shifts.values()), rules=rules, top10=top, sla=sla,
                floods=floods, findings=findings)


def render_markdown(r):
    def inline_id(value):
        # 标识符和组合标识符的分隔符均不含反引号。
        return f"`{value}`"

    s, p = r["summary"], r["policy"]
    lines = [f"# {TITLE}", "", NOTE, "", f"截止 {r['as_of']}，全部参数均为{TAG}。",
             f"人均班次上限 {p['cap']}，误报线 {p['fp_pct']}%，量占比线 {p['volume_pct']}%，"
             f"洪泛线 {p['window_minutes']} 分钟内 {p['flood_count']} 条，每条误报 {p['minutes_per_fp']} 分钟。",
             "", "## 压缩与工时", "",
             f"原始事件 {s['raw_events']} → 告警 {s['alerts']} → 事件单 {s['incidents']}，"
             f"压缩比 {s['compression']}:1，缩减 {s['reduction_pct']}%，"
             f"预计可回收 {s['reclaimable_hours']} 小时。", "", "## 风险提示", ""]
    lines.extend(f"- **{f['level']}** {f['code']}  {inline_id(f['subject'])}"
                 for f in r["findings"])
    if not r["findings"]:
        lines.append("无预警。")

    def table(title, headers, rows, *, id_columns=()):
        lines.extend(["", "## " + title, "", "|" + headers + "|",
                      "|" + "---|" * (headers.count("|") + 1)])
        for row in rows:
            cells = ["—" if x is None else str(x) for x in row]
            for i in id_columns:
                cells[i] = inline_id(cells[i])
            lines.append("|" + "|".join(cells) + "|")

    table("每日班次", "班次|开始|结束|人数|告警|人均", (x.values() for x in r["shifts"]),
          id_columns=(0,))
    table("规则分类占比", "规则|告警|TP %|FP %|良性真阳性 %|未分诊 %|量占比 %",
          ([x["rule"], x["alerts"], *x["rates_pct"].values(), x["volume_pct"]] for x in r["rules"]),
          id_columns=(0,))
    table("误报 Pareto Top-10", "规则|误报|贡献 %|累计 %|小时", (x.values() for x in r["top10"]),
          id_columns=(0,))
    table("SLA（分钟）", "级别|指标|目标|完成|待办|超时|P50|P90|均值",
          ([tier, k, *v.values()] for tier, row in r["sla"].items() for k, v in row.items()))
    table("疑似洪泛循环", "规则|事件单|峰值|起|止", (x.values() for x in r["floods"]),
          id_columns=(0, 1))
    return "\n".join(lines)


def build_demo_data():
    def time(minute):
        return f"2026-01-01T08:{minute:02d}:00Z"
    alerts = [dict(id=f"A{i}", rule="Burst" if i else "Baseline",
                   incident="CaseB" if i else "CaseA", shift="Day",
                   severity="High" if i else "Critical", verdict="FP" if i else "TP",
                   raw_events=12, occurred=time(0), detected=time(2),
                   ack=time(13) if not i else time(5), resolved=time(20))
              for i in range(6)]
    return dict(as_of=time(50), shifts=[dict(id="Day", start=time(0), end=time(59), analysts=1)],
                alerts=alerts)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 重复字段")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", token):
        raise ValueError("非法数字或精度")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] " + message + "\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_int=decimal_token,
                              parse_float=decimal_token, parse_constant=decimal_token,
                              object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=fixed, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(f["level"] == "CRITICAL" for f in report["findings"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
