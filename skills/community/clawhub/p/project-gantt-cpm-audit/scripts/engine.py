#!/usr/bin/env python3
"""咨询与信息化项目 CPM 工期复算与延期审计。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

TITLE = "咨询与信息化项目里程碑甘特图关键路径（CPM）工期复算、浮时校验与延期连锁影响测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复算，不构成最终审计结论或合同认定。"
ZERO = Decimal("0")
PATH_BUDGET = 50000


def fmt(n):
    return format(n, "f").rstrip("0").rstrip(".") if n and n.as_tuple().exponent < 0 else (
        format(n, "f") if n else "0")


def days(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal, str)):
        raise ValueError(f"{key} 应为十进制天数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 十进制格式错误")
    n = Decimal(value)
    if not n.is_finite() or n.copy_abs() > Decimal("1000000") or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 绝对值最多一百万天，小数最多十二位")
    if n < ZERO and key != "duration":
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def fields(obj, required, optional):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required | optional:
        raise ValueError(f"字段错误，必填 {sorted(required)}，可选 {sorted(optional)}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff][A-Za-z0-9_.\u4e00-\u9fff-]{0,63}", value):
        raise ValueError("任务标识格式错误")
    return value


def read_network(rows, delays, alerts):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("tasks 需要 1 至 10000 项")
    pred, duration = {}, {}
    for row in rows:
        fields(row, {"id", "duration"}, {"predecessors"})
        t = identifier(row["id"])
        if t in pred:
            raise ValueError(f"任务 ID 重复 {t}")
        parents = row.get("predecessors", [])
        if not isinstance(parents, list):
            raise ValueError("predecessors 必须为数组")
        pred[t] = [identifier(p) for p in parents]
        if len(set(pred[t])) != len(parents):
            raise ValueError(f"{t} 前置依赖重复")
        duration[t] = days(row["duration"], "duration")
        if duration[t] < ZERO:
            alerts.append(dict(level="CRITICAL", code="NEGATIVE_DURATION",
                               message=f"{t} 工期为负 {fmt(duration[t])} 天"))
    if not isinstance(delays, dict) or not delays.keys() <= pred.keys():
        raise ValueError("actual_delays 必须为已知任务 ID 到延期天数的对象")
    extra = {t: days(delays.get(t, 0), "actual_delays") for t in pred}
    succ = {t: [] for t in pred}
    for t, parents in pred.items():
        for p in parents:
            if p in succ:
                succ[p].append(t)
            else:
                alerts.append(dict(level="CRITICAL", code="UNKNOWN_PREDECESSOR",
                                   message=f"{t} 的前置任务 {p} 不存在"))
    try:
        order = list(TopologicalSorter(pred).static_order())
    except CycleError as exc:
        alerts.append(dict(level="CRITICAL", code="CYCLE",
                           message="循环依赖 " + " → ".join(exc.args[1])))
        order = []
    return pred, succ, order, duration, extra


def paths(order, pred, succ, es, ef, ls):
    # 只沿零总浮时且紧接的边走，排除跨越正间隔的捷径。
    edges = {t: [s for s in succ[t] if es[s] == ls[s] and ef[t] == es[s]]
             for t in order if es[t] == ls[t]}
    roots = [t for t in edges if not pred[t]]
    # 预估完整展开所需的 ID 数量，指数级分支保留无损邻接表。
    counts, sizes = {}, {}
    for t in reversed(order):
        if t in edges:
            counts[t] = sum(counts[s] for s in edges[t]) or 1
            sizes[t] = counts[t] + sum(sizes[s] for s in edges[t])
    if sum(sizes[t] for t in roots) > PATH_BUDGET:
        return roots, edges, None
    result = []
    for root in roots:
        chain = [root]
        stack = [iter(edges[root])]
        while stack:
            child = next(stack[-1], None)
            if child is None:
                if not edges[chain[-1]]:
                    result.append(chain.copy())
                stack.pop()
                chain.pop()
            else:
                chain.append(child)
                stack.append(iter(edges[child]))
    return roots, edges, result


def schedule(pred, succ, order, duration, start, deadline, baseline=None):
    es, ef, ls, lf = {}, {}, {}, {}
    for t in order:
        es[t] = max((ef[p] for p in pred[t]), default=ZERO)
        ef[t] = es[t] + duration[t]
    finish = max(ef.values())
    for t in reversed(order):
        lf[t] = min((ls[s] for s in succ[t]), default=finish)
        ls[t] = lf[t] - duration[t]
    roots, edges, expanded = paths(order, pred, succ, es, ef, ls)
    rows = {}
    for t in pred:
        free = min((es[s] for s in succ[t]), default=finish) - ef[t]
        old = baseline["tasks"][t] if baseline else None
        rows[t] = dict(duration=duration[t], es=es[t], ef=ef[t], ls=ls[t], lf=lf[t],
                       total_float=ls[t] - es[t], free_float=free, critical=ls[t] == es[t],
                       start_slip=es[t] - old["es"] if old else ZERO,
                       finish_slip=ef[t] - old["ef"] if old else ZERO)
    delivery = (start + timedelta(days=int(finish))).isoformat() if start else None
    return dict(total_duration=finish, delivery_date=delivery,
                delivery_slip=finish - baseline["total_duration"] if baseline else ZERO,
                overrun=max(ZERO, finish - deadline), tasks=rows,
                critical_roots=roots, critical_successors=edges, critical_paths=expanded)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, {"tasks", "contract_deadline"}, {"actual_delays", "start_date"})
        deadline = days(data["contract_deadline"], "contract_deadline")
        start = None
        if "start_date" in data:
            raw = data["start_date"]
            if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
                raise ValueError("start_date 格式应为 YYYY-MM-DD")
            start = date.fromisoformat(raw)
        alerts = []
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                      start_date=data.get("start_date"), contract_deadline=deadline,
                      alerts=alerts, baseline=None, scenario=None)
        pred, succ, order, duration, extra = read_network(
            data["tasks"], data.get("actual_delays", {}), alerts)
        if alerts:
            return report
        base = report["baseline"] = schedule(pred, succ, order, duration, start, deadline)
        if "actual_delays" in data:
            revised = {t: duration[t] + extra[t] for t in pred}
            report["scenario"] = schedule(pred, succ, order, revised, start, deadline, base)
        for key, label in (("baseline", "基线"), ("scenario", "延期情景")):
            plan = report[key]
            if plan and plan["overrun"]:
                alerts.append(dict(level="CRITICAL", code=key.upper() + "_OVERRUN",
                                   message=f"{label}超期 {fmt(plan['overrun'])} 天"))
        if any(extra.values()):
            alerts.append(dict(level="WARNING", code="DELAY",
                               message=f"存在追加耗时，交付推迟 {fmt(report['scenario']['delivery_slip'])} 天"))
        return report


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"起点 {r['start_date'] or '第 0 天'}，合同期限 {fmt(r['contract_deadline'])} 天。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    if not r["baseline"]:
        lines.append("依赖或工期冲突，暂停排程。")
    for key, label in (("baseline", "基线"), ("scenario", "延期情景")):
        plan = r[key]
        if not plan:
            continue
        lines += ["", f"## {label}", "",
                  f"总工期 {fmt(plan['total_duration'])} 天，交付日期 {plan['delivery_date'] or '未指定起点'}，"
                  f"交付推迟 {fmt(plan['delivery_slip'])} 天，超期 {fmt(plan['overrun'])} 天。",
                  "", "### 关键路径", ""]
        if plan["critical_paths"] is None:
            lines.append("按关键后继表读取，起点为 " + "、".join(plan["critical_roots"]))
            lines.extend(f"- {t} → {'、'.join(children) or '（终点）'}"
                         for t, children in plan["critical_successors"].items())
        else:
            lines.extend("- " + " → ".join(path) for path in plan["critical_paths"])
        lines += ["", "|任务|工期|ES|EF|LS|LF|总浮时|自由浮时|开始推迟|完成推迟|关键|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
        for t, row in plan["tasks"].items():
            values = [fmt(row[k]) for k in ("duration", "es", "ef", "ls", "lf",
                                            "total_float", "free_float", "start_slip", "finish_slip")]
            lines.append("|" + "|".join([t, *values, "是" if row["critical"] else "否"]) + "|")
    return "\n".join(lines)


def demo():
    return dict(start_date="2026-04-01", contract_deadline=8,
                tasks=[dict(id="调研", duration=2),
                       dict(id="配置", duration=5, predecessors=["调研"]),
                       dict(id="数据整理", duration=3, predecessors=["调研"]),
                       dict(id="联调", duration=1, predecessors=["配置", "数据整理"]),
                       dict(id="验收", duration=0, predecessors=["联调"])],
                actual_delays={"数据整理": "3.5"})


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("JSON 非有限数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal,
            parse_int=Decimal, parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
        output = (json.dumps(report, default=fmt, ensure_ascii=False, indent=2)
                  if args.format == "json" else render_markdown(report))
    except (ValueError, DecimalException, OSError, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
