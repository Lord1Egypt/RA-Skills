#!/usr/bin/env python3
"""按月新增对象队列求解单次生命周期转层。"""
import argparse
from bisect import bisect_left
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "多云对象存储分层（Standard/IA/Archive）生命周期策略与跨区回源流量成本优化器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作成本测算辅助工具，不构成最终审计结论。请复核合同费率、恢复时延与保留义务。"
Z, ONE, MONTH = D(0), D(1), D(30)
KB_PER_GB = D(1048576)
# 最短天数，最小计费 KB
LIMITS = {"Standard": (Z, Z), "IA": (MONTH, D(128)),
          "Archive": (D(90), Z), "DeepArchive": (D(180), Z)}


def plain(n):
    if not n:
        return "0"
    value = format(n, "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def amount(scaled):
    return plain((scaled / MONTH).quantize(D("0.00000001"), rounding=ROUND_HALF_UP))


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def number(v, key, *, whole=False, positive=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 要求十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", v):
        raise ValueError(f"{key} 格式无效")
    n = D(v)
    if (not n.is_finite() or not Z <= n < D("1000000000000")
            or not -12 <= n.as_tuple().exponent <= 12 or (positive and not n)
            or (whole and n != n.to_integral_value())):
        raise ValueError(f"{key} 超出范围或精度不符")
    return abs(n) if n else Z


def groups(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("分组必须为非空数组")
    seen = set()
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key)
                or key.lower() in ("nan", "infinity", "inf") or key in seen):
            raise ValueError("分组 ID 无效或重复")
        seen.add(key)
        yield row


def rates(obj):
    fields(obj, " ".join(LIMITS))
    result = {}
    for tier in LIMITS:
        item = obj[tier]
        fields(item, "storage put_1000 retrieval")
        result[tier] = tuple(number(item[k], k) for k in ("storage", "put_1000", "retrieval"))
    if any(result["Standard"][1:]):
        raise ValueError("Standard 转入与取回费必须为零")
    return result


def solve(row, prices, alert):
    fields(row, "id size_kb monthly_objects life_days reads current")
    size = number(row["size_kb"], "size_kb", whole=True, positive=True)
    count = number(row["monthly_objects"], "monthly_objects", whole=True, positive=True)
    life = number(row["life_days"], "life_days", whole=True, positive=True)
    current = row["current"]
    fields(current, "tier day")
    active = current["tier"]
    start = number(current["day"], "day", whole=True)
    if (not isinstance(active, str) or active not in LIMITS or start >= life
            or (active == "Standard" and start)):
        raise ValueError("当前层级与转层日冲突")
    if not isinstance(row["reads"], list):
        raise ValueError("reads 必须为数组")
    ages, prefix = [], [Z]
    candidates = {Z, life - ONE}
    for event in row["reads"]:
        fields(event, "day per_object")
        day = number(event["day"], "day", whole=True)
        if day >= life or (ages and day <= ages[-1]):
            raise ValueError("访问日必须严格递增且小于寿命")
        ages.append(day)
        prefix.append(prefix[-1] + number(event["per_object"], "per_object", positive=True))
        candidates.add(day)
        if day + ONE < life:
            candidates.add(day + ONE)

    gb = size * count / KB_PER_GB
    standard = gb * prices["Standard"][0]
    baseline = standard * life

    def quote(tier, day, *, cost_only=False):
        minimum, floor = LIMITS[tier]
        storage, put, retrieval = prices[tier]
        billed = max(size, floor)
        duration = life - day
        short = max(Z, minimum - duration)
        cold = billed * count / KB_PER_GB * storage
        reads = prefix[-1] - prefix[bisect_left(ages, day)]
        # 全程以费用的 30 倍比较，避免循环小数影响排序。
        parts = dict(storage=standard * day + cold * duration, penalty=cold * short,
                     transition=count * put * MONTH / D(1000),
                     retrieval=reads * gb * retrieval * MONTH)
        cost = sum(parts.values(), Z)
        if cost_only:
            return cost
        relation = "equal" if cost == baseline else "lower" if cost < baseline else "higher"
        return cost, dict(tier=tier, day=plain(day), billed_kb=plain(billed),
                          padding_ratio=plain((billed / size).quantize(D("0.000001"))),
                          short_days=plain(short), **{k: amount(v) for k, v in parts.items()},
                          total=amount(cost), vs_standard=relation)

    actual, now = quote(active, start)
    best, chosen = actual, now
    options = []
    for tier, (minimum, _) in LIMITS.items():
        # 两次访问之间成本分段线性，最短计费期为唯一额外折点。
        days = {Z} if tier == "Standard" else candidates | {max(Z, life - minimum)}
        points = [(quote(tier, d, cost_only=True), d) for d in sorted(days)]
        cost, first = min(points)
        _, plan = quote(tier, first)
        latest = None
        # 从右侧寻找首个不亏端点。至相邻亏损端点之间单调，整数二分。
        for index in reversed(range(len(points))):
            value, low = points[index]
            if value <= baseline:
                if index + 1 < len(points):
                    high = points[index + 1][1]
                    while high - low > ONE:
                        mid = (low + high) // D(2)
                        if quote(tier, mid, cost_only=True) <= baseline:
                            low = mid
                        else:
                            high = mid
                latest = plain(low)
                break
        options.append(dict(plan, latest_nonloss_day=latest))
        if cost < best:
            best, chosen = cost, plan
    if active == "IA" and size < LIMITS["IA"][1]:
        alert("CRITICAL" if D(128) >= size * D(10) else "WARNING",
              "IA_PADDING", f"IA 计费容量放大 {now['padding_ratio']} 倍", row["id"])
    if D(now["short_days"]) and prices[active][0]:
        alert("WARNING", "EARLY_DELETE", f"最短计费期尚差 {now['short_days']} 天", row["id"])
    delta = actual - best
    return actual, best, dict(id=row["id"], current=now, optimal=chosen, alternatives=options,
                              monthly_savings=amount(delta), annual_savings=amount(delta * D(12)))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        fields(data, "buckets")
        alerts, buckets = [], []
        total = optimal = Z
        for bucket in groups(data["buckets"]):
            fields(bucket, "id rates bins origin_gb replica_gb replicas egress_rate "
                           "multipart_gb oldest_days versions_gb version_limit_days")
            prices = rates(bucket["rates"])

            def alert(level, code, message, bin_id=None):
                alerts.append(dict(bucket=bucket["id"], bin_id=bin_id, level=level,
                                   code=code, message=message))

            def num(key, whole=False):
                return number(bucket[key], key, whole=whole)

            origin, replica, copies = num("origin_gb"), num("replica_gb"), num("replicas", True)
            rate = num("egress_rate")
            pending, age = num("multipart_gb"), num("oldest_days", True)
            versions = num("versions_gb")
            limit = bucket["version_limit_days"]
            if limit is not None:
                number(limit, "version_limit_days", whole=True, positive=True)
            if (replica and not copies) or (age and not pending):
                raise ValueError("复制量与副本数或残片量与日龄冲突")
            transfer = origin + replica * copies
            egress = transfer * rate
            if egress:
                alert("WARNING", "CROSS_REGION", f"跨区合计 {plain(transfer)} GB，复制倍数 {plain(copies)}")
            if pending and age >= D(7):
                alert("WARNING", "MULTIPART", f"未完成上传最久已达 {plain(age)} 天")
            if versions and limit is None:
                alert("WARNING", "UNBOUNDED_VERSIONS", f"历史版本 {plain(versions)} GB 无期限")
            upload = pending * prices["Standard"][0]
            history = versions * prices["Standard"][0]
            old = new = (egress + upload + history) * MONTH
            bins = []
            for row in groups(bucket["bins"]):
                before, after, detail = solve(row, prices, alert)
                old += before
                new += after
                bins.append(detail)
            total += old
            optimal += new
            buckets.append(dict(id=bucket["id"], bins=bins, transfer_gb=plain(transfer),
                                egress=amount(egress * MONTH), multipart=amount(upload * MONTH),
                                versions=amount(history * MONTH), current_monthly=amount(old),
                                optimal_monthly=amount(new)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, buckets=buckets, alerts=alerts,
                    current_monthly=amount(total), optimal_monthly=amount(optimal),
                    monthly_savings=amount(total - optimal), annual_savings=amount((total - optimal) * D(12)))


def build_demo_data():
    return dict(buckets=[dict(id="cloud-A", origin_gb=240, replica_gb=120, replicas=2,
        egress_rate="0.05", multipart_gb=45, oldest_days=9, versions_gb=80, version_limit_days=None,
        rates={tier: dict(storage=s, put_1000=p, retrieval=r)
               for tier, s, p, r in [
                   ("Standard", "0.12", 0, 0), ("IA", "0.06", "0.01", "0.02"),
                   ("Archive", "0.02", "0.03", "0.06"), ("DeepArchive", "0.01", "0.05", "0.12")]},
        bins=[dict(id="tiny", size_kb=10, monthly_objects=500000, life_days=25,
                   reads=[], current=dict(tier="IA", day=5)),
              dict(id="logs", size_kb=1048576, monthly_objects=1000, life_days=365,
                   reads=[dict(day=6, per_object=4)], current=dict(tier="Standard", day=0))])])


def markdown(r):
    lines = ["# " + TITLE, "", "所有费率与策略阈值均为" + POLICY + "。", NOTICE, "",
             f"现行月费 {r['current_monthly']}，优化后 {r['optimal_monthly']}，"
             f"月省 {r['monthly_savings']}，年省 {r['annual_savings']}。", "", "## 风险提示"]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['bucket']}/{a['bin_id'] or '全桶'}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    for b in r["buckets"]:
        lines += ["", "## " + b["id"], "",
                  f"跨区 {b['transfer_gb']} GB，流量费 {b['egress']}，残片费 {b['multipart']}，"
                  f"历史版本费 {b['versions']}。月费 {b['current_monthly']} → {b['optimal_monthly']}。"]
        for row in b["bins"]:
            lines += ["", f"### {row['id']}　月省 {row['monthly_savings']}，年省 {row['annual_savings']}", "",
                      "|方案|层级|起始日|计费 KB|存储|早删|转入|取回|月费|较 Standard|最晚不亏日|",
                      "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
            for label, q in [("当前", row["current"]), ("最优", row["optimal"])] + [
                    ("候选", p) for p in row["alternatives"]]:
                lines.append(f"|{label}|{q['tier']}|{q['day']}|{q['billed_kb']}|{q['storage']}|"
                             f"{q['penalty']}|{q['transition']}|{q['retrieval']}|{q['total']}|{q['vs_standard']}|"
                             f"{q.get('latest_nonloss_day', '—') or '无'}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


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
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=D, parse_float=D, parse_constant=D)
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print("[ERROR] 输入无效", str(exc) if type(exc) is ValueError else "请检查文件或数据格式", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
