#!/usr/bin/env python3
"""制造成本滚算与五项差异核对。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

TITLE = "制造业多级 BOM 成本滚算、报废良率损耗与标准成本-实际成本差异桥审计器"
ZERO, ONE = D("0"), D("1")
STEP = D("0.000000000001")
LABELS = dict(material_price="材料价格", material_usage="材料用量",
              labor_rate="人工费率", labor_efficiency="人工效率", yield_scrap="良率与报废")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, *, positive=False, rate=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 数值格式无效")
    n = D(value)
    if n < ZERO or (positive and not n) or (rate and n >= ONE):
        raise ValueError(f"{key} 超出范围")
    return n or ZERO


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("物料标识无效")
    return value


def parse_nodes(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("nodes 需要 1 至 128 个节点")
    nodes = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("节点须为对象")
        if "children" in row:
            keys = "hours rate actual_hours actual_rate machine_hours overhead_rate"
            fields(row, "id children " + keys)
            if not isinstance(row["children"], list) or not row["children"]:
                raise ValueError("children 须为非空数组")
            edges = {}
            for edge in row["children"]:
                fields(edge, "id qty scrap actual_scrap")
                child = identifier(edge["id"])
                if child in edges:
                    raise ValueError("同父项下子件重复")
                edges[child] = (number(edge["qty"], "qty", positive=True),
                                number(edge["scrap"], "scrap", rate=True),
                                number(edge["actual_scrap"], "actual_scrap", rate=True))
        else:
            keys = "price actual_price actual_qty sources"
            fields(row, "id " + keys)
            edges = {}
        code = identifier(row["id"])
        if code in nodes:
            raise ValueError("节点重复")
        node = {k: number(row[k], k) for k in keys.split()}
        if not edges and (not node["sources"] or node["sources"] % ONE):
            raise ValueError("sources 须为正整数")
        nodes[code] = dict(node, edges=edges)
    if any(child not in nodes for node in nodes.values() for child in node["edges"]):
        raise ValueError("子件引用不存在")
    return nodes


def plain(value):
    if isinstance(value, D):
        s = format(value or ZERO, "f")
        return s.rstrip("0").rstrip(".") if "." in s else s
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def calculate(data):
    with localcontext() as ctx:
        # 每条边最多 18 位整数及 12 位小数，最长路径 127 条边。
        ctx.prec = 4096
        ctx.rounding = ROUND_HALF_UP
        return plain(audit(data))


def audit(data):
    fields(data, "root output actual_total nodes", "policy")
    root = identifier(data["root"])
    output = number(data["output"], "output", positive=True)
    actual = number(data["actual_total"], "actual_total")
    policy = data.get("policy", {})
    fields(policy, "", "price_limit scrap_limit")
    price_limit = number(policy.get("price_limit", "0.05"), "price_limit")
    scrap_limit = number(policy.get("scrap_limit", "0.02"), "scrap_limit")
    if scrap_limit > ONE:
        raise ValueError("scrap_limit 不得超过 1")
    nodes = parse_nodes(data["nodes"])
    if root not in nodes:
        raise ValueError("根节点不存在")
    alerts = []
    report = dict(title=TITLE, disclaimer="仅作成本复核辅助工具，不构成最终审计结论。",
                  policy=dict(status="拟议 / PENDING_POLICY_PARAM", price_limit=price_limit,
                              scrap_limit=scrap_limit), root=root, output=output,
                  actual_total=actual, alerts=alerts)

    def alert(code, item, level="WARNING"):
        alerts.append(dict(level=level, code=code, item=item))

    try:
        order = list(TopologicalSorter({k: sorted(nodes[k]["edges"])
                                        for k in sorted(nodes)}).static_order())
    except CycleError as exc:
        alert("BOM_CYCLE", " -> ".join(exc.args[1]), "CRITICAL")
        return report

    demand = {k: [ZERO, ZERO] for k in order}
    demand[root] = [output, output]
    edges = []
    for parent in reversed(order):
        sq, adjusted = demand[parent]
        if not sq:
            raise ValueError("存在根节点不可达的物料")
        for child, (qty, scrap, observed) in sorted(nodes[parent]["edges"].items()):
            gross = (qty / (ONE - scrap)).quantize(STEP)
            revised = (qty / (ONE - observed)).quantize(STEP)
            demand[child][0] += sq * gross
            demand[child][1] += adjusted * revised
            edges.append(dict(parent=parent, child=child, gross=gross,
                              adjusted_gross=revised, scrap_delta=observed - scrap))
            if abs(observed - scrap) > scrap_limit:
                alert("SCRAP_DRIFT", parent + " -> " + child)

    costs = {}
    parts = []
    bridge = dict.fromkeys(LABELS, ZERO)
    adjusted_overhead = ZERO
    for code in order:
        node = nodes[code]
        sq, adjusted = demand[code]
        material = labor = overhead = ZERO
        if node["edges"]:
            labor = node["hours"] * node["rate"]
            overhead = node["machine_hours"] * node["overhead_rate"]
            adjusted_overhead += adjusted * overhead
            hours = node["actual_hours"]
            bridge["labor_rate"] += (node["actual_rate"] - node["rate"]) * hours
            bridge["labor_efficiency"] += (hours - adjusted * node["hours"]) * node["rate"]
            bridge["yield_scrap"] += (adjusted - sq) * (labor + overhead)
            for child, (qty, scrap, _) in sorted(node["edges"].items()):
                gross = (qty / (ONE - scrap)).quantize(STEP)
                material += gross * costs[child]["material"]
                labor += gross * costs[child]["labor"]
                overhead += gross * costs[child]["overhead"]
        else:
            material = node["price"]
            delta = node["actual_price"] - material
            bridge["material_price"] += delta * node["actual_qty"]
            bridge["material_usage"] += (node["actual_qty"] - adjusted) * material
            bridge["yield_scrap"] += (adjusted - sq) * material
            if abs(delta) > price_limit * material:
                alert("PRICE_DRIFT", code)
            if node["sources"] == ONE:
                alert("SINGLE_SOURCE", code)
            parts.append(dict(id=code, cost=sq * material, price_delta=delta))
        costs[code] = dict(id=code, standard_qty=sq, adjusted_qty=adjusted,
                           material=material, labor=labor, overhead=overhead,
                           unit_cost=material + labor + overhead)

    parts.sort(key=lambda p: (-p["cost"], p["id"]))
    base = costs[root]["material"] * output
    cumulative = ZERO
    for part in parts:
        cumulative += part["cost"]
        part["cumulative_share"] = (cumulative / base).quantize(STEP) if base else None
    standard = costs[root]["unit_cost"] * output
    total = actual - standard
    explained = sum(bridge.values(), ZERO)
    if total != explained:
        alert("BRIDGE_BREAK", root, "CRITICAL")
    report.update(rollup=list(costs.values()), edges=edges, pareto=parts,
                  standard_total=standard, adjusted_overhead=adjusted_overhead,
                  bridge=bridge, bridge_sum=explained, total_variance=total, gap=total - explained)
    return report


def build_demo_data():
    return dict(root="FG", output=10, actual_total=365, nodes=[
        dict(id="FG", hours=1, rate=5, actual_hours=11, actual_rate=6,
             machine_hours=1, overhead_rate=2,
             children=[dict(id="SUB", qty=1, scrap=0, actual_scrap=0)]),
        dict(id="SUB", hours=1, rate=2, actual_hours=10, actual_rate=2,
             machine_hours=0, overhead_rate=0,
             children=[dict(id="RAW", qty="1.8", scrap="0.1", actual_scrap="0.2")]),
        dict(id="RAW", price=10, actual_price=11, actual_qty=23, sources=1)])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"阈值 {p['status']}，价格相对偏差 {p['price_limit']}，报废率绝对偏差 {p['scrap_limit']}。",
             f"成品 {r['root']}，合格产量 {r['output']}，实际总成本 {r['actual_total']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['item']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    if "bridge" not in r:
        return "\n".join(lines + ["", "存在循环，停止滚算。"])

    def table(title, headings, rows):
        lines.extend(["", "## " + title, "", "|" + headings + "|",
                      "|---" * len(headings.split("|")) + "|"])
        for row in rows:
            lines.append("|" + "|".join(v if v is not None else "—" for v in row.values()) + "|")

    table("单位标准成本滚算", "物料|批次标准量|调整量|材料|人工|制造费用|单位成本", r["rollup"])
    table("报废与毛用量", "父项|子件|标准毛量|调整毛量|报废率变化", r["edges"])
    table("材料成本帕累托排序", "物料|批次成本|单价变化|累计占比", r["pareto"])
    lines += ["", "## 五项差异桥", "", "正数表示超支，金额单位为元。", ""]
    lines.extend(f"- {LABELS[k]}差异 {v}" for k, v in r["bridge"].items())
    lines += ["", f"标准总成本 {r['standard_total']}，调整后吸收制造费用 {r['adjusted_overhead']}。",
              f"总差异 {r['total_variance']}，桥合计 {r['bridge_sum']}，未解释差额 {r['gap']}。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("不允许非有限数")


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
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=str, parse_float=str, parse_constant=invalid_constant)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
