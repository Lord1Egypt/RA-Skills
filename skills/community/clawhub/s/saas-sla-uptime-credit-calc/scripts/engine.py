#!/usr/bin/env python3
"""商业 SaaS 月度 SLA 核算。"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业 SaaS / 云服务月度可用率、豁免窗口扣除与阶梯赔付抵扣核算器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅为辅助核算工具，不构成最终审计、赔付或解约认定。"
ZERO = D(0)
DEFAULT = dict(tiers=[dict(below_pct="99.9", credit_pct=10),
                      dict(below_pct=99, credit_pct=25),
                      dict(below_pct=95, credit_pct=50)],
               cap_pct=30, claim_days=30, notice_hours=24,
               consecutive_months=3, rolling_breaches=4)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(value, key, low=0, high=10000):
    require(isinstance(value, list) and low <= len(value) <= high,
            f"{key} 需要 {low} 至 {high} 条记录")
    return value


def number(value, key, high=100, places=6, low=0):
    require(not isinstance(value, bool) and isinstance(value, (int, str, D))
            and re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", str(value)),
            f"{key} 须为普通十进制数")
    n = D(value)
    require(n.is_finite() and D(low) <= n <= D(high) and n.as_tuple().exponent >= -places,
            f"{key} 超出范围或精度")
    return abs(n) if n else ZERO


def fixed(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def policy(raw):
    fields(raw, "", " ".join(DEFAULT))
    p = {**DEFAULT, **raw}
    limits = dict(claim_days=(0, 3650), notice_hours=(0, 8760),
                  consecutive_months=(1, 12), rolling_breaches=(1, 12))
    for key, (low, high) in limits.items():
        p[key] = number(p[key], key, high, 0, low)
    p["cap_pct"] = number(p["cap_pct"], "cap_pct")
    tiers = []
    previous, rate = D(101), ZERO
    for t in rows(p["tiers"], "tiers", 1, 100):
        fields(t, "below_pct credit_pct")
        threshold = number(t["below_pct"], "below_pct")
        credit = number(t["credit_pct"], "credit_pct")
        require(0 < threshold < previous and credit > rate,
                "阈值须为正且严格递减，抵扣率须为正且严格递增")
        tiers.append(dict(below_pct=threshold, credit_pct=credit))
        previous, rate = threshold, credit
    p["tiers"] = tiers
    return p


def parse_time(value, day_only=False):
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    if not day_only:
        pattern += r"T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
    require(isinstance(value, str) and re.fullmatch(pattern, value), "UTC 日期或时间格式错误")
    return date.fromisoformat(value) if day_only else datetime.fromisoformat(value[:-1])


def seconds(delta):
    return D(delta.days) * 86400 + D(delta.seconds)


def identifier(value, seen):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value)
            and value not in seen, "标识无效或重复")
    seen.add(value)
    return value


def merge(windows):
    result = []
    for start, end in sorted(windows):
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def overlap(outages, exemptions):
    total = ZERO
    i = j = 0
    while i < len(outages) and j < len(exemptions):
        a, b = outages[i]
        c, d = exemptions[j]
        if min(b, d) > max(a, c):
            total += seconds(min(b, d) - max(a, c))
        if b <= d:
            i += 1
        else:
            j += 1
    return total


def windows(sku, first, stop, p, seen, alert):
    groups = []
    accepted = []
    for key in ("incidents", "exclusions"):
        spans = []
        for row in rows(sku[key], key):
            exclusion = key == "exclusions"
            if exclusion:
                fields(row, "id start end kind", "evidence notice_at")
            else:
                fields(row, "id start end")
            ref = identifier(row["id"], seen)
            start, end = parse_time(row["start"]), parse_time(row["end"])
            require(first <= start < end <= stop, "窗口倒序、为空或超出账月")
            if exclusion:
                kind = row["kind"]
                require(kind in ("maintenance", "customer", "force_majeure"), "未知豁免类型")
                if "notice_at" in row:
                    require(kind == "maintenance", "仅维护可填 notice_at")
                    notice = parse_time(row["notice_at"])
                    require(notice <= start, "通知晚于维护开始")
                if "evidence" in row:
                    identifier(row["evidence"], set())
                else:
                    alert("WARNING", "NO_EVIDENCE", f"{ref} 缺凭证，拒绝豁免")
                    continue
                if kind == "maintenance" and (
                        "notice_at" not in row or notice == start
                        or seconds(start - notice) < p["notice_hours"] * 3600):
                    alert("WARNING", "NOTICE_REJECTED", f"{ref} 未提前充分通知，拒绝豁免")
                    continue
                accepted.append(ref)
            spans.append((start, end))
        groups.append(merge(spans))
    outages, exemptions = groups
    gross = sum((seconds(b - a) for a, b in outages), ZERO)
    return gross, overlap(outages, exemptions), accepted


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "month claim_date skus", "policy")
        month = data["month"]
        require(isinstance(month, str), "month 须为 YYYY-MM")
        first = parse_time(month + "-01T00:00:00Z")
        stop = (first + timedelta(days=31)).replace(day=1)
        total = seconds(stop - first)
        p = policy(data.get("policy", {}))
        deadline = stop.date() + timedelta(days=int(p["claim_days"]) - 1)
        claim = parse_time(data["claim_date"], True)
        require(claim >= stop.date(), "申报日须在账月结束后")
        timely = claim <= deadline
        alerts, results = [], []
        seen_skus, seen_windows = set(), set()
        payable = ZERO
        for sku in rows(data["skus"], "skus", 1, 1000):
            fields(sku, "id monthly_fee incidents exclusions prior_breaches")
            name = identifier(sku["id"], seen_skus)
            fee = number(sku["monthly_fee"], "monthly_fee", 10**15, 2)
            history = rows(sku["prior_breaches"], "prior_breaches", 11, 11)
            require(all(type(x) is bool for x in history), "历史须为布尔值")

            def alert(level, code, message):
                alerts.append(dict(sku=name, level=level, code=code, message=message))

            gross, excluded, accepted = windows(sku, first, stop, p, seen_windows, alert)
            net = gross - excluded
            numerator = (total - net) * 100
            rate = ZERO
            for tier in p["tiers"]:
                if numerator < total * tier["below_pct"]:
                    rate = tier["credit_pct"]
            breach = rate > ZERO
            if breach:
                alert("CRITICAL", "SLA_BREACH", "月可用率低于约定目标")
                if not timely:
                    alert("CRITICAL", "CLAIM_LATE", "申报逾期，本次可抵扣额归零")
                if rate > p["cap_pct"]:
                    alert("WARNING", "CAP_APPLIED", "赔付比例受月度上限限制")
            months = history + [breach]
            rolling = sum((D(1) for hit in months if hit), ZERO)
            streak = ZERO
            for hit in reversed(months):
                if not hit:
                    break
                streak += 1
            eligible = streak >= p["consecutive_months"] or rolling >= p["rolling_breaches"]
            if eligible:
                alert("CRITICAL", "CHRONIC", "达到持续违约解约复核条件")
            capped = fixed(fee * min(rate, p["cap_pct"]) / 100)
            due = capped if timely else "0.00"
            payable += D(due)
            results.append(dict(id=name, monthly_fee=fixed(fee), accepted_exclusions=accepted,
                                gross_seconds=gross, excluded_seconds=excluded, net_seconds=net,
                                net_minutes=fixed(net / 60, "0.000000"),
                                uptime_pct=fixed(numerator / total, "0.000000000"),
                                breach=breach, credit_pct=rate, gross_credit=fixed(fee * rate / 100),
                                capped_credit=capped, claimable=due, consecutive=streak,
                                rolling_12=rolling, termination_eligible=eligible))
        return dict(policy=TAG, parameters=p, disclaimer=NOTE, month=month, total_seconds=total,
                    total_minutes=total / 60, claim_date=data["claim_date"],
                    deadline=deadline.isoformat(), timely=timely, skus=results,
                    total_claimable=fixed(payable), alerts=alerts)


def build_demo_data():
    def span(ref, start, end, **extra):
        return dict(id=ref, start=f"2026-04-{start}T00:00:00Z",
                    end=f"2026-04-{end}T00:00:00Z", **extra)

    return dict(month="2026-04", claim_date="2026-05-30", skus=[
        dict(id="API", monthly_fee="1200.00", prior_breaches=[False]*9 + [True]*2,
             incidents=[span("I1", "02", "04"), span("I2", "03", "05")],
             exclusions=[span("E1", "02", "03", kind="maintenance", evidence="LogA",
                              notice_at="2026-04-01T00:00:00Z"),
                         span("E2", "03", "04", kind="maintenance", evidence="LogB")]),
        dict(id="Web", monthly_fee=600, prior_breaches=[False]*11, incidents=[], exclusions=[])])


def render_markdown(r):
    p = r["parameters"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## {r['month']} · {r['policy']}",
             f"全月 {r['total_minutes']} 分钟，月费抵扣上限 {p['cap_pct']}%，维护提前 {p['notice_hours']} 小时。",
             "阶梯（取满足条件的最高抵扣率）：" + "，".join(
                 f"低于 {t['below_pct']}% 抵扣 {t['credit_pct']}%" for t in p["tiers"]),
             f"连续 {p['consecutive_months']} 月或近 12 月累计 {p['rolling_breaches']} 月违约触发解约复核。",
             f"月末后 {p['claim_days']} 日内申报，截止 {r['deadline']}，申报 {r['claim_date']}（"
             + ("按期" if r["timely"] else "逾期") + "）。", "",
             "|SKU|停机秒|豁免秒|净秒|可用率|月费（元）|抵扣率|原额|封顶后|可申报|连续/累计违约月|解约复核|",
             "|---|" + "---:|" * 11]
    for s in r["skus"]:
        lines.append(f"|{s['id']}|{s['gross_seconds']}|{s['excluded_seconds']}|{s['net_seconds']}|"
                     f"{s['uptime_pct']}%|{s['monthly_fee']}|{s['credit_pct']}%|{s['gross_credit']}|"
                     f"{s['capped_credit']}|{s['claimable']}|{s['consecutive']}/{s['rolling_12']}|"
                     + ("是" if s["termination_eligible"] else "否") + "|")
    lines += ["", f"**可申报合计 {r['total_claimable']} 元**", "", "## 风险提示"]
    lines.extend(f"- **{a['level']}** {a['sku']} {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def literal(token):
    require(re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", token), "无效数字")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=literal, parse_float=literal,
            parse_constant=literal, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=lambda n: format(n, "f"))
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
