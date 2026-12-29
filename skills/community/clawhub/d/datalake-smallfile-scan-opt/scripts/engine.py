#!/usr/bin/env python3
"""单表当前快照与月查询负载离线审计。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据湖（Parquet / Iceberg / Delta）小文件合并（Compaction）与分区剪枝扫描成本审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计结论或删除授权。扫描差额不代表可实现节省。"
Z, ONE, HUNDRED = D("0"), D("1"), D("100")
MB, TB = D("1000000"), D("1000000000000")
SMALL, LIMIT = D("16"), D("70")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def records(items, schema, seen, optional=False):
    if not isinstance(items, list) or (not items and not optional):
        raise ValueError("需要数组，分区、活动文件及查询不能为空")
    for row in items:
        fields(row, "id " + schema)
        key = row["id"]
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", key)
                or key.lower() in ("nan", "inf", "infinity") or key in seen):
            raise ValueError("标识无效或重复")
        seen.add(key)
        yield key, row


def plain_decimal(token, label="JSON 数值"):
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{label} 格式错误")
    return D(token)


def number(value, label, *, positive=False, money=False):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError(f"{label} 需要十进制数")
    n = plain_decimal(value, label) if isinstance(value, str) else D(value)
    if (not n.is_finite() or n < Z or n >= D("1e24") or n.as_tuple().exponent < -6
            or (positive and not n) or (not money and n != n.to_integral_value())):
        raise ValueError(f"{label} 超出范围、精度或整数约束")
    return n.copy_abs() if n else Z


def fixed(n, unit="1"):
    n = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(n if n else n.copy_abs(), "f")


def ratio(a, b):
    return fixed(a / b, "0.000001") if b else None


def usd(n):
    return fixed(n, "0.01")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "partitions queries scan_usd_per_tb compaction_usd", "target_mb inactive_files")
    target = number(data.get("target_mb", "256"), "target_mb")
    if not D("128") <= target <= D("256"):
        raise ValueError("target_mb 须在 128 至 256 之间")
    price = number(data["scan_usd_per_tb"], "scan_usd_per_tb", money=True)
    compute = number(data["compaction_usd"], "compaction_usd", money=True)
    alerts, parts, logs = [], [], []
    files = set()

    def metrics(key, count, size, small, goal):
        if small * HUNDRED > LIMIT * count:
            alerts.append(dict(level="CRITICAL", code="SMALL_FILE_BLOAT", scope=key,
                               message="小文件占比超过 70%，查询可能变慢"))
        elif count > goal:
            alerts.append(dict(level="WARNING", code="EXCESS_OPENS", scope=key,
                               message="文件打开次数超过合并目标"))
        return dict(id=key, files=fixed(count), bytes=fixed(size), small_files=fixed(small),
                    small_pct=ratio(small * HUNDRED, count), target_files=fixed(goal),
                    open_factor=ratio(count, goal))

    total = count = small = goal = Z
    block = target * MB
    for key, part in records(data["partitions"], "files", set()):
        size = tiny = n = Z
        for _, item in records(part["files"], "bytes", files):
            length = number(item["bytes"], "bytes", positive=True)
            size += length
            n += ONE
            if length < SMALL * MB:
                tiny += ONE
        planned = min(n, (size + block - ONE) // block)
        parts.append(metrics(key, n, size, tiny, planned))
        total += size
        count += n
        small += tiny
        goal += planned
    table = metrics("*", count, total, small, goal)

    hits = runs = scanned = returned = projected = full_cost = Z
    schema = "scanned_bytes returned_bytes partitions_read filter_hit monthly_runs projected_bytes"
    sizes = sorted(D(p["bytes"]) for p in parts)
    capacity = [Z]
    for size in reversed(sizes):
        capacity.append(capacity[-1] + size)
    for key, row in records(data["queries"], schema, set()):
        read = number(row["scanned_bytes"], "scanned_bytes")
        result = number(row["returned_bytes"], "returned_bytes")
        after = number(row["projected_bytes"], "projected_bytes")
        touched = number(row["partitions_read"], "partitions_read")
        times = number(row["monthly_runs"], "monthly_runs", positive=True)
        hit = row["filter_hit"]
        if type(hit) is not bool or not result <= after <= read:
            raise ValueError("filter_hit 必须是布尔值，返回量 ≤ 预计扫描量 ≤ 扫描量")
        if (touched > D(len(parts)) or read > capacity[int(touched)] or read < touched
                or (hit and touched == D(len(parts)))):
            raise ValueError("读取分区数与扫描量或剪枝记录冲突")
        unpruned = read == total
        cost = read * price / TB
        waste = (read - result) * price / TB
        if unpruned:
            alerts.append(dict(level="CRITICAL", code="FULL_SCAN", scope=key,
                               message="全表扫描且无分区剪枝，请核查过滤条件"))
            full_cost += waste * times
        if hit:
            hits += times
        runs += times
        scanned += read * times
        returned += result * times
        projected += after * times
        logs.append(dict(id=key, scanned_bytes=fixed(read), returned_bytes=fixed(result),
                         projected_bytes=fixed(after), partitions_read=fixed(touched),
                         filter_hit=hit, monthly_runs=fixed(times), full_scan=unpruned,
                         waste_bytes=fixed(read - result), waste_pct=ratio((read - result) * HUNDRED, read),
                         scan_usd=usd(cost), waste_usd=usd(waste)))

    reclaim = {"snapshot": Z, "orphan": Z}
    for _, item in records(data.get("inactive_files", []), "bytes kind expired vacuumed", files, True):
        length = number(item["bytes"], "bytes", positive=True)
        kind = item["kind"]
        if kind not in tuple(reclaim) or any(type(item[k]) is not bool for k in ("expired", "vacuumed")):
            raise ValueError("回收类型或状态无效")
        if item["expired"] and not item["vacuumed"]:
            reclaim[kind] += length

    savings = (scanned - projected) * price / TB
    monthly = dict(runs=fixed(runs), filter_hit_pct=ratio(hits * HUNDRED, runs),
                   scanned_bytes=fixed(scanned), returned_bytes=fixed(returned),
                   projected_bytes=fixed(projected), scan_usd=usd(scanned * price / TB),
                   waste_usd=usd((scanned - returned) * price / TB),
                   full_scan_waste_usd=usd(full_cost), savings_usd=usd(savings))
    roi = dict(compaction_usd=usd(compute), first_month_net_usd=usd(savings - compute),
               first_month_roi_pct=ratio((savings - compute) * HUNDRED, compute),
               payback_months=ratio(compute, savings))
    vacuum = dict(snapshot_bytes=fixed(reclaim["snapshot"]), orphan_bytes=fixed(reclaim["orphan"]),
                  reclaimable_bytes=fixed(sum(reclaim.values(), Z)))
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, target_mb=fixed(target),
                small_lt_mb=fixed(SMALL), critical_gt_pct=fixed(LIMIT),
                scan_usd_per_tb=fixed(price, "0.000001"), table=table, partitions=parts,
                queries=logs, monthly=monthly, roi=roi, vacuum=vacuum, alerts=alerts)



def build_demo_data():
    return dict(scan_usd_per_tb="5", compaction_usd="6",
                partitions=[dict(id="pA", files=[dict(id=f"a{i}", bytes="8000000") for i in range(20)]),
                            dict(id="pB", files=[dict(id="b", bytes="200000000")])],
                queries=[dict(id="qA", scanned_bytes="360000000", returned_bytes="10000000",
                              partitions_read=2, filter_hit=False, monthly_runs=6000, projected_bytes="160000000"),
                         dict(id="qB", scanned_bytes="200000000", returned_bytes="200000000",
                              partitions_read=1, filter_hit=True, monthly_runs=2000, projected_bytes="200000000")],
                inactive_files=[dict(id="old", bytes="8000000", kind="snapshot", expired=True, vacuumed=False)])


def render_markdown(r):
    m, v, roi = r["monthly"], r["vacuum"], r["roi"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"策略与预测均为{POLICY}。目标 {r['target_mb']} MB，"
             f"小文件 < {r['small_lt_mb']} MB，严重阈值 > {r['critical_gt_pct']}%。"
             f"扫描单价 {r['scan_usd_per_tb']} USD/TB。— 表示分母为零。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['scope']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 分区与全表（*）", "", "|标识|字节|文件|小文件|占比 %|目标文件|打开倍数|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for p in [*r["partitions"], r["table"]]:
        lines.append("|{id}|{bytes}|{files}|{small_files}|{small_pct}|{target_files}|{open_factor}|".format(**p))
    lines += ["", "## 单次扫描与月负载", "", "|查询|月次数|分区数|命中|全扫|扫描 B|返回 B|预计 B|差额 B|差额 %|费用 USD|差额 USD|",
              "|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    keys = ("id monthly_runs partitions_read filter_hit full_scan scanned_bytes returned_bytes "
            "projected_bytes waste_bytes waste_pct scan_usd waste_usd").split()
    for q in r["queries"]:
        lines.append("|" + "|".join("—" if q[k] is None else str(q[k]) for k in keys) + "|")
    lines += ["", "月执行 {runs} 次，过滤命中 {filter_hit_pct}%。扫描 {scanned_bytes} B，返回 {returned_bytes} B，"
              "预计扫描 {projected_bytes} B。扫描费 {scan_usd} USD，差额 {waste_usd} USD，"
              "其中全扫差额 {full_scan_waste_usd} USD。".format(**m),
              "", "## 合并收益与回收候选", "",
              f"合并成本 {roi['compaction_usd']} USD，预计月节省 {m['savings_usd']} USD，"
              f"首月净收益 {roi['first_month_net_usd']} USD，首月 ROI（%）{roi['first_month_roi_pct'] or '—'}，"
              f"回本月数 {roi['payback_months'] or '—'}。",
              "", "过期快照 {snapshot_bytes} B，孤儿文件 {orphan_bytes} B，可回收合计 {reclaimable_bytes} B。".format(**v)]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("非有限 JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=plain_decimal, parse_float=plain_decimal,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (OSError, UnicodeError, DecimalException, RecursionError):
        print("[ERROR] 文件、编码、嵌套深度或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
