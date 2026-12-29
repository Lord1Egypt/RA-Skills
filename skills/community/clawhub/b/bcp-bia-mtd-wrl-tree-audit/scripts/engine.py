#!/usr/bin/env python3
"""脱敏 BCP / BIA 依赖图与中断影响审计。"""

import argparse
from collections import deque
from contextlib import suppress
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from graphlib import TopologicalSorter, CycleError
import json
from pathlib import Path
import re
import sys

TITLE = "企业业务连续性计划（BCP）影响分析（BIA）、最大可容忍中断（MTD）与依赖树冲突审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助分析，不构成最终审计、ISO 22301 认证或监管结论。"
HOURS = tuple(map(D, ("1", "4", "24", "72")))
DEFAULT_LIMITS = ("10000", "100000", "1000000")
DRILL_DAYS = D("365")
COSTS = ("revenue_loss", "sla_penalty", "regulatory_exposure")
DRILLS = ("tabletop", "failover")
CONTROLS = ("single_vendor", "alternate_supplier", "manual_workaround")
MAX_ALERT_PATH_IDS = 250_000


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 限整数部分15位、小数部分6位的普通十进制数")
    n = D(value)
    if n < 0:
        raise ValueError(f"{key} 不得为负")
    return n or D("0")


def fixed(n):
    return format(n, "f")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("ID 应为字母开头的 1 至 40 位 ASCII 字母、数字、下划线或短横线")
    if value.lower() in ("nan", "infinity", "inf"):
        raise ValueError("ID 不得使用非有限数保留字")
    return value


def dependencies(row):
    refs = row["depends_on"]
    if not isinstance(refs, list) or len(refs) > 64:
        raise ValueError("depends_on 须为最多 64 项的数组")
    ids = [identifier(ref) for ref in refs]
    if len(set(ids)) != len(ids):
        raise ValueError("重复依赖")
    return ids


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def components(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 2000:
        raise ValueError("components 需 1 至 2000 项")
    nodes = {}
    for row in rows:
        vendor = isinstance(row, dict) and row.get("kind") == "vendor"
        fields(row, "id kind rto_h rpo_h depends_on" + (" " + " ".join(CONTROLS) if vendor else ""))
        key = identifier(row["id"])
        if key in nodes:
            raise ValueError("重复组件 ID")
        if row["kind"] not in ("application", "infra", "cloud", "vendor", "facility"):
            raise ValueError("无效组件类型")
        if vendor and any(type(row[k]) is not bool for k in CONTROLS):
            raise ValueError("供应商控制项须为布尔值")
        nodes[key] = dict(row, depends_on=dependencies(row),
                          rto_h=number(row["rto_h"], "rto_h"), rpo_h=number(row["rpo_h"], "rpo_h"))
    graph = {key: row["depends_on"] for key, row in nodes.items()}
    if any(ref not in nodes for refs in graph.values() for ref in refs):
        raise ValueError("引用未知组件")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        raise ValueError("组件依赖存在环路") from exc
    return nodes


def impact(process, limits):
    rates = {k: number(process[k + "_per_h"], k + "_per_h") for k in COSTS}
    rows = []
    for h in HOURS:
        amounts = {k: (v * h).quantize(D("0.01"), rounding=ROUND_HALF_UP)
                   for k, v in rates.items()}
        total = sum(amounts.values(), D("0"))
        tier = next((label for limit, label in zip(limits, ("Tier 3", "Tier 2", "Tier 1"))
                     if total < limit), "Tier 0")
        rows.append(dict(hours=fixed(h), **{k: fixed(v) for k, v in amounts.items()},
                         total=fixed(total), tier=tier))
    return rows


class AlertCollector:
    """跨流程累计实际输出的路径长度，包括重复路径与演练告警。"""

    def __init__(self):
        self.items = []
        self.path_ids = 0

    def add(self, level, code, path, message):
        if self.path_ids + len(path) > MAX_ALERT_PATH_IDS:
            raise ValueError(f"全部告警路径的 ID 总数超过上限 {MAX_ALERT_PATH_IDS}")
        self.path_ids += len(path)
        self.items.append(dict(level=level, code=code, path=path, message=message))


def walk(pid, roots, nodes, work, mtd, rpo, critical, alerts):
    parents = dict.fromkeys(roots)
    queue = deque(roots)
    checks = []
    while queue:
        key = queue.popleft()
        node = nodes[key]
        recovery = node["rto_h"] + work
        checks.append(dict(id=key, kind=node["kind"], parent_id=parents[key] or pid,
                           rto_h=fixed(node["rto_h"]), recovery_h=fixed(recovery),
                           rpo_h=fixed(node["rpo_h"])))
        violations = []
        if recovery > mtd:
            violations.append(("MTD_CONFLICT", f"恢复合计 {fixed(recovery)} h 超过 MTD {fixed(mtd)} h"))
        if node["rpo_h"] > rpo:
            violations.append(("RPO_CONFLICT", f"组件 RPO {fixed(node['rpo_h'])} h 超过流程 {fixed(rpo)} h"))
        if (critical and node["kind"] == "vendor" and node["single_vendor"]
                and not node["alternate_supplier"] and not node["manual_workaround"]):
            violations.append(("VENDOR_SPOF", "关键流程仅有单一供应商，无备选供应商或人工替代"))
        if violations:
            path = []
            cursor = key
            while cursor is not None:
                path.append(cursor)
                cursor = parents[cursor]
            for code, message in violations:
                alerts.add("CRITICAL", code, [pid, *reversed(path)], message)
        for child in node["depends_on"]:
            if child not in parents:
                parents[child] = key
                queue.append(child)
    return checks


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "as_of processes components", "tier_limits")
    today = day(data["as_of"])
    raw = data.get("tier_limits", list(DEFAULT_LIMITS))
    if not isinstance(raw, list) or len(raw) != 3:
        raise ValueError("tier_limits 需三个数值")
    limits = [number(v, "tier_limits") for v in raw]
    if not D("0") < limits[0] < limits[1] < limits[2]:
        raise ValueError("分级金额须为严格递增的正数")
    nodes = components(data["components"])
    processes = data["processes"]
    if not isinstance(processes, list) or not 1 <= len(processes) <= 100:
        raise ValueError("processes 需 1 至 100 项")
    ids = set(nodes)
    reached = set()
    results, alerts = [], AlertCollector()
    for p in processes:
        fields(p, "id mtd_h work_recovery_h rpo_h depends_on revenue_loss_per_h "
                  "sla_penalty_per_h regulatory_exposure_per_h tabletop failover")
        pid = identifier(p["id"])
        if pid in ids:
            raise ValueError("重复 ID")
        ids.add(pid)
        roots = dependencies(p)
        if not roots or not nodes.keys() >= set(roots):
            raise ValueError("流程必须引用已知组件")
        mtd, work, rpo = (number(p[k], k) for k in ("mtd_h", "work_recovery_h", "rpo_h"))
        if not mtd:
            raise ValueError("mtd_h 必须为正")
        impacts = impact(p, limits)
        tier = impacts[-1]["tier"]
        critical = tier in ("Tier 0", "Tier 1")
        checks = walk(pid, roots, nodes, work, mtd, rpo, critical, alerts)
        reached.update(c["id"] for c in checks)
        ages = {}
        for drill, label in zip(DRILLS, ("桌面推演", "故障切换")):
            age = None if p[drill] is None else D((today - day(p[drill])).days)
            if age is not None and age < 0:
                raise ValueError(f"{drill} 晚于审计日")
            ages[drill] = None if age is None else fixed(age)
            if age is None or age > DRILL_DAYS:
                reason = "无记录" if age is None else f"距今 {fixed(age)} 天，已逾期"
                alerts.add("CRITICAL" if critical else "WARN",
                           drill.upper() + ("_MISSING" if age is None else "_OVERDUE"),
                           [pid], label + reason)
        results.append(dict(id=pid, mtd_h=fixed(mtd), work_recovery_h=fixed(work),
                            rpo_h=fixed(rpo), tier=tier, impacts=impacts, checks=checks, drill_days=ages))
    if reached != nodes.keys():
        raise ValueError("存在未被任何流程覆盖的组件")
    return dict(policy=POLICY, disclaimer=NOTICE, as_of=today.isoformat(),
                tier_limits=list(map(fixed, limits)), drill_limit_days=fixed(DRILL_DAYS),
                processes=results, alerts=alerts.items)


def build_demo_data():
    return dict(as_of="2026-01-01", processes=[
        dict(id="PAY", mtd_h=4, work_recovery_h=1, rpo_h=1, depends_on=["APP"],
             revenue_loss_per_h=2000, sla_penalty_per_h=100, regulatory_exposure_per_h=50,
             tabletop="2025-01-01", failover="2024-12-31"),
        dict(id="ARCHIVE", mtd_h=48, work_recovery_h=2, rpo_h=8, depends_on=["SITE"],
             revenue_loss_per_h=10, sla_penalty_per_h=0, regulatory_exposure_per_h=0,
             tabletop="2024-12-31", failover="2025-12-01")],
        components=[
            dict(id="APP", kind="application", rto_h=3, rpo_h=1, depends_on=["AUTH"]),
            dict(id="AUTH", kind="vendor", rto_h=24, rpo_h=2, depends_on=["SITE"],
                 single_vendor=True, alternate_supplier=False, manual_workaround=False),
            dict(id="SITE", kind="facility", rto_h=2, rpo_h=0, depends_on=[])])


def markdown_id(value):
    # identifier() excludes backticks and table delimiters.
    return f"`{value}`"


def markdown_lines(r):
    yield from (
        f"# {TITLE}", "", r["disclaimer"], "",
        f"审计日 {r['as_of']}。{r['policy']}。分级下限（Tier 2、1、0）为 "
        f"{'、'.join(r['tier_limits'])} 元，演练期限 {r['drill_limit_days']} 天。",
        "", "## 风险提示", "")
    for a in r["alerts"]:
        path = " → ".join(map(markdown_id, a["path"]))
        yield f"- **{a['level']}** {a['code']}　{path}　{a['message']}"
    if not r["alerts"]:
        yield "无预警。"
    for p in r["processes"]:
        d = p["drill_days"]
        yield from (
            "", f"## {markdown_id(p['id'])} · {p['tier']}", "",
            f"MTD {p['mtd_h']} h，工作恢复 {p['work_recovery_h']} h，RPO {p['rpo_h']} h。",
            f"演练间隔（天）　桌面推演 {d['tabletop'] or '无记录'}，故障切换 {d['failover'] or '无记录'}。",
            "", "|中断小时|收入损失（元）|SLA 罚金（元）|监管敞口（元）|合计（元）|分级|",
            "|---:|---:|---:|---:|---:|---|")
        for i in p["impacts"]:
            yield "|" + "|".join(i[k] for k in ("hours", *COSTS, "total", "tier")) + "|"
        yield from ("", "|上游|组件|类型|RTO (h)|含工作恢复 (h)|RPO (h)|",
                    "|---|---|---|---:|---:|---:|")
        for c in p["checks"]:
            yield (f"|{markdown_id(c['parent_id'])}|{markdown_id(c['id'])}|{c['kind']}|"
                   f"{c['rto_h']}|{c['recovery_h']}|{c['rpo_h']}|")


def render_markdown(r):
    return "\n".join(markdown_lines(r))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def emit_report(report, fmt, strict_exit):
    try:
        if fmt == "json":
            json.dump(report, sys.stdout, ensure_ascii=False, indent=2, allow_nan=False)
            print()
        else:
            for line in markdown_lines(report):
                print(line)
        sys.stdout.flush()
    except (OSError, ValueError) as exc:
        # close() 可能再次刷新失败。关闭流，避免解释器退出时重试并改写退出码为 120。
        with suppress(OSError, ValueError):
            sys.stdout.close()
        print(f"[ERROR] 标准输出写入失败，{exc}", file=sys.stderr)
        return 1
    return 2 if strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_bytes().decode("utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=number, parse_float=number, parse_constant=number)
        return emit_report(calculate(data), args.format, args.strict_exit)
    except MemoryError:
        print("[ERROR] 内存不足，无法完成审计报告", file=sys.stderr)
        return 1
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
