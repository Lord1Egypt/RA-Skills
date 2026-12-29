#!/usr/bin/env python3
"""共享数据库与块存储配额、突发积分及租户争用审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多租户共享数据库/存储 IOPS 突发配额、吞吐饥饿与嘈杂邻居（Noisy Neighbor）审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，非最终审计结论。隔离收益为线性情景估算，需压测验证。"
ZERO = D("0")
PCT = D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 十进制格式无效")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= D("1000000000000")
            or n.as_tuple().exponent < -6 or (positive and not n)):
        raise ValueError(f"{key} 数值越界或精度无效")
    return n or ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    return fmt(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def simulate(t, alerts):
    capacity = t["capacity_io"]
    balance = t["initial_io"]
    if balance > capacity:
        raise ValueError("初始积分超过桶容量")
    timeline = t["timeline"]
    if not isinstance(timeline, list) or not 1 <= len(timeline) <= 1000:
        raise ValueError("timeline 需要 1 至 1000 段")
    start = ZERO
    rows = []
    for segment in timeline:
        fields(segment, "end_s demand_iops")
        end = number(segment["end_s"], "end_s")
        demand = number(segment["demand_iops"], "demand_iops")
        if end <= start:
            raise ValueError("end_s 必须从零之后严格递增")
        delta = demand - t["min_iops"]
        cost = delta * (end - start)
        denied = max(ZERO, cost - balance)
        throttle = None
        if denied:
            throttle = rounded(start + balance / delta)
            alerts.append(dict(level="CRITICAL", code="CREDIT_THROTTLE",
                               message=f"{t['id']} 在截至 {fmt(end)} 秒的区间积分不足，"
                                       f"约从 {throttle} 秒开始限流，缺口 {fmt(denied)} IO"))
        balance = min(capacity, max(ZERO, balance - cost))
        rows.append(dict(end_s=end, demand_iops=demand, balance_io=balance,
                         denied_io=denied, throttle_at_s=throttle))
        start = end
    return rows


def tenant(row, seen, alerts):
    numeric = "min_iops min_mbps actual_iops latency_ms capacity_io initial_io"
    fields(row, "id tier1 uncapped timeline " + numeric)
    name = row["id"]
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", name)
            or name in seen):
        raise ValueError("租户 ID 格式无效或重复")
    seen.add(name)
    if any(type(row[key]) is not bool for key in ("tier1", "uncapped")):
        raise ValueError("tier1 与 uncapped 须为布尔值")
    t = row.copy()
    for key in numeric.split():
        t[key] = number(row[key], key)
    t["timeline"] = simulate(t, alerts)
    return t


def placement(tenants, total, cap, limit, alerts):
    victims = [t for t in tenants if t["tier1"] and t["latency_ms"] > limit]
    heavy = []
    for t in tenants:
        if not t["uncapped"] or t["actual_iops"] * PCT <= total * cap:
            continue
        peers = [v["id"] for v in victims if v is not t]
        if peers:
            heavy.append(t)
            alerts.append(dict(level="CRITICAL", code="NOISY_NEIGHBOR",
                               message=f"{t['id']} 无上限且占比超标，同池一级租户 "
                                       + "、".join(peers) + " 延迟超标"))
        else:
            alerts.append(dict(level="WARN", code="HIGH_SHARE",
                               message=f"{t['id']} 无上限且占比超标，未见其他一级租户延迟超标"))
    heavy.sort(key=lambda t: (-t["actual_iops"], t["id"]))
    plan = []
    for t in heavy:
        relief = []
        for v in victims:
            if v is t:
                continue
            saved = (v["latency_ms"] - limit) * t["actual_iops"] / total
            relief.append(dict(id=v["id"], relief_ms=rounded(saved),
                               projected_ms=rounded(v["latency_ms"] - saved)))
        plan.append(dict(id=t["id"], action="迁至独享分片或卷", freed_iops=t["actual_iops"],
                         victims=relief))
    return plan


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "safe_iops safe_mbps tenants", "share_cap_pct latency_limit_ms")
    cap = number(data.get("share_cap_pct", 60), "share_cap_pct", True)
    limit = number(data.get("latency_limit_ms", 20), "latency_limit_ms", True)
    if cap > PCT:
        raise ValueError("占比阈值不得超过 100")
    rows = data["tenants"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("tenants 需要 1 至 100 条")
    alerts = []
    seen = set()
    tenants = [tenant(row, seen, alerts) for row in rows]
    report = dict(policy=POLICY, disclaimer=NOTICE, share_cap_pct=cap,
                  latency_limit_ms=limit, tenants=tenants, alerts=alerts)
    for unit in ("iops", "mbps"):
        safe = number(data["safe_" + unit], "safe_" + unit, True)
        guaranteed = sum((t["min_" + unit] for t in tenants), ZERO)
        report["safe_" + unit] = safe
        report["guaranteed_" + unit] = guaranteed
        if guaranteed > safe:
            alerts.append(dict(level="CRITICAL", code="OVERSOLD_" + unit.upper(),
                               message=f"{unit.upper()} 保底超售，缺口 {fmt(guaranteed - safe)}"))

    total = sum((t["actual_iops"] for t in tenants), ZERO)
    squares = sum((t["actual_iops"] ** 2 for t in tenants), ZERO)
    count = D(len(tenants))
    report["actual_iops"] = total
    report["jain_index"] = rounded(total ** 2 / (count * squares)) if total else None
    guaranteed = report["guaranteed_iops"]
    safe = report["safe_iops"]
    oversold = guaranteed > safe
    fair_den = guaranteed if oversold else count * safe
    for t in tenants:
        # Distribute spare capacity equally; scale guarantees proportionally if oversold.
        fair_num = t["min_iops"] if oversold else t["min_iops"] * count + safe - guaranteed
        t["fair_pct"] = rounded(PCT * fair_num / fair_den)
        t["actual_pct"] = t["gap_pp"] = None
        if total:
            actual = t["actual_iops"]
            t["actual_pct"] = rounded(PCT * actual / total)
            # Subtract exact cross-products before division to preserve half-unit ties.
            gap_num = actual * fair_den - fair_num * total
            t["gap_pp"] = rounded(PCT * gap_num / (total * fair_den))
    report["plan"] = placement(tenants, total, cap, limit, alerts)
    return report


def build_demo_data():
    def sample(name, tier, minimum, actual, latency, peak):
        return dict(id=name, tier1=tier, uncapped=not tier, min_iops=minimum,
                    min_mbps=60, actual_iops=actual, latency_ms=latency,
                    capacity_io=600, initial_io=300,
                    timeline=[dict(end_s=2, demand_iops=peak),
                              dict(end_s=4, demand_iops=100)])
    return dict(safe_iops=1000, safe_mbps=100,
                tenants=[sample("A", False, 400, 800, 8, 800),
                         sample("B", True, 600, 200, 45, 600)])


def render_markdown(r):
    def show(n):
        return "无" if n is None else fmt(n) if isinstance(n, D) else n

    def literal(text):
        # An underscore in a valid ID can delimit Markdown emphasis.
        return text.replace("_", r"\_")

    lines = [f"# {TITLE}", "", NOTICE, "",
             f"安全上限及阈值均为{POLICY}。无上限租户占比 > {fmt(r['share_cap_pct'])}%，"
             f"一级租户延迟 > {fmt(r['latency_limit_ms'])} ms。", "",
             "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{literal(a['message'])}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 保底合计 / 安全上限", "",
              f"IOPS {fmt(r['guaranteed_iops'])} / {fmt(r['safe_iops'])}，"
              f"MB/s {fmt(r['guaranteed_mbps'])} / {fmt(r['safe_mbps'])}。", "",
              f"实测总 IOPS {fmt(r['actual_iops'])}，Jain 公平指数 {show(r['jain_index'])}。", "",
              "|租户|实测 IOPS|实际 %|应得 %|差值（百分点）|延迟 ms|", "|---|---:|---:|---:|---:|---:|"]
    for t in r["tenants"]:
        lines.append(f"|{literal(t['id'])}|" + "|".join(show(t[k]) for k in
                     ("actual_iops", "actual_pct", "fair_pct", "gap_pp", "latency_ms")) + "|")
    lines += ["", "## 突发积分模拟", "", "|租户|截至秒|需求 IOPS|余额 IO|缺口 IO|限流起点秒|",
              "|---|---:|---:|---:|---:|---:|"]
    for t in r["tenants"]:
        for segment in t["timeline"]:
            lines.append(f"|{literal(t['id'])}|" + "|".join(map(show, segment.values())) + "|")
    lines += ["", "## 独立隔离情景（收益不可叠加）", ""]
    if not r["plan"]:
        lines.append("无符合联合条件的租户。")
    for p in r["plan"]:
        lines.append(f"- {literal(p['id'])} {p['action']}，释放 {fmt(p['freed_iops'])} IOPS")
        for v in p["victims"]:
            lines.append(f"  - {literal(v['id'])} 预计降低 {v['relief_ms']} ms，降至 {v['projected_ms']} ms")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    return number(token, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_int=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
        output = (json.dumps(report, ensure_ascii=False, default=fmt, indent=2)
                  if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
