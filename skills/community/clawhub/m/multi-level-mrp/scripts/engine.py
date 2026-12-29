#!/usr/bin/env python3
"""多层物料净需求展开，按自然日计算。"""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, Inexact, ROUND_HALF_UP, localcontext
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

TITLE = "多层物料净需求展开"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作计划辅助工具，不构成最终审计结论或下单指令。"
ZERO = D(0)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,6})?", token):
        raise ValueError("只接受普通十进制数，整数最多 30 位，小数最多 6 位")
    return D(token)


def loads(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = numeric_token(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不能为负")
    return n or ZERO


def display(n):
    # 直接格式化，避免补齐六位小数占用计算精度。
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        return format(n, ".6f").rstrip("0").rstrip(".")


def fields(obj, spec):
    if not isinstance(obj, dict) or obj.keys() != set(spec.split()):
        raise ValueError(f"对象字段必须恰为 {spec}")


def array(obj, key):
    rows = obj[key]
    if not isinstance(rows, list):
        raise ValueError(f"{key} 必须是数组")
    return rows


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("物料标识限 1 至 64 个字母、汉字、数字、下划线、点或连字符")
    return value


def events(item, key):
    totals = defaultdict(lambda: ZERO)
    previous = None
    for row in array(item, key):
        fields(row, "date qty")
        raw = row["date"]
        if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            raise ValueError("日期格式须为 YYYY-MM-DD")
        day = date.fromisoformat(raw)
        if previous and day < previous:
            raise ValueError(f"{key} 日期逆序")
        totals[day] += number(row["qty"], "qty")
        previous = day
    return totals


def validate(data):
    fields(data, "items")
    materials = {}
    graph = TopologicalSorter()
    for item in array(data, "items"):
        fields(item, "id stock lot lead_days demand receipts children")
        name = identifier(item["id"])
        if name in materials:
            raise ValueError("物料 ID 重复")
        lead = number(item["lead_days"], "lead_days")
        if lead != lead.to_integral_value() or lead >= D(date.max.toordinal()):
            raise ValueError("提前期须为日历范围内的非负整数")
        graph.add(name)
        children = {}
        for edge in array(item, "children"):
            fields(edge, "id usage")
            child = identifier(edge["id"])
            usage = number(edge["usage"], "usage")
            if child in children or not usage:
                raise ValueError("同一父件下子件不能重复，单耗须为正")
            children[child] = usage
            graph.add(child, name)
        materials[name] = dict(stock=number(item["stock"], "stock"),
                               lot=number(item["lot"], "lot"), lead=timedelta(days=int(lead)),
                               demand=events(item, "demand"), receipts=events(item, "receipts"),
                               children=children)
    if not materials:
        raise ValueError("items 不能为空")
    for item in materials.values():
        if not item["children"].keys() <= materials.keys():
            raise ValueError("子件未定义")
    return materials, graph


def plan(item, materials):
    stock, lot = item["stock"], item["lot"]
    demand, receipts = item["demand"], item["receipts"]
    rows = []
    for day in sorted(demand.keys() | receipts.keys()):
        gross, scheduled = demand[day], receipts[day]
        available = stock + scheduled
        shortage = max(ZERO, gross - available)
        # 正数取余可精确判断批量整除，避免先做近似除法。
        remainder = shortage % lot
        planned = shortage + (lot - remainder if remainder else ZERO)
        release = None
        if planned:
            release = day - item["lead"]
            for child, usage in item["children"].items():
                materials[child]["demand"][release] += planned * usage
        closing = available + planned - gross
        rows.append(dict(date=day.isoformat(), opening=display(stock), scheduled=display(scheduled),
                         gross=display(gross), shortage=display(shortage), planned=display(planned),
                         release_date=release.isoformat() if release else None,
                         closing=display(closing)))
        stock = closing
    return rows


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 4096
        ctx.rounding = ROUND_HALF_UP
        ctx.traps[Inexact] = True
        materials, graph = validate(data)
        alerts, plans = [], []
        pending = set(materials)
        for name in sorted(materials):
            if not materials[name]["lot"]:
                alerts.append(dict(level="CRITICAL", code="ZERO_LOT", message=f"{name} 批量为零"))
        try:
            graph.prepare()
        except CycleError as exc:
            alerts.append(dict(level="CRITICAL", code="CYCLE",
                               message="循环依赖 " + " → ".join(exc.args[1])))
        # 仅完成已核算的父件，避免缺少上游需求时输出虚假的子件计划。
        while ready := graph.get_ready():
            for name in sorted(ready):
                item = materials[name]
                if item["lot"]:
                    plans.append(dict(id=name, rows=plan(item, materials)))
                    pending.remove(name)
                    graph.done(name)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                    blocked=sorted(pending), plans=plans)


def build_demo_data():
    return {"items": [
        dict(id="成品", stock=2, lot=5, lead_days=2,
             demand=[dict(date="2026-05-10", qty=9)],
             receipts=[dict(date="2026-05-10", qty=1)],
             children=[dict(id="组件", usage="1.5")]),
        dict(id="组件", stock=3, lot=4, lead_days=1, demand=[], receipts=[], children=[]),
        dict(id="待核件", stock=0, lot=0, lead_days=0, demand=[], receipts=[], children=[]),
    ]}


def escape_underscores(text):
    return text.replace("_", r"\_")


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"批量与提前期均为{POLICY}。{NOTICE}", "",
             "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {escape_underscores(a['message'])}"
                 for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    if report["blocked"]:
        lines += ["", "暂停计算：" + "、".join(escape_underscores(name) for name in report["blocked"])]
    lines += ["", "## 分物料计划", "", "计划到货量即对应投放量，数量显示至多六位小数。"]
    for item in report["plans"]:
        lines += ["", f"### {escape_underscores(item['id'])}", ""]
        if not item["rows"]:
            lines.append("无需求或到货记录。")
            continue
        lines += ["|日期|期初|已排到货|毛需求|净缺口|计划到货|投放日|期末|",
                  "|---|---:|---:|---:|---:|---:|---|---:|"]
        for row in item["rows"]:
            lines.append("|" + "|".join(v or "—" for v in row.values()) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        elif args.input == Path("-"):
            data = loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
