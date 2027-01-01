#!/usr/bin/env python3
"""商业楼宇公摊面积分级核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业楼宇公摊面积分级核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作面积核算辅助工具，不构成最终审计或测绘结论。"
ZERO = D("0")
UNIT = D("0.01")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("面积和比率须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,6})?", token):
        raise ValueError("限普通十进制，整数最多30位，小数最多6位")
    n = D(token)
    if n < ZERO:
        raise ValueError("面积和比率不可为负")
    # 去掉负零的符号，同时保留输入的小数位数。
    return n.copy_abs()


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(sorted(required)))


def records(items, key):
    if not isinstance(items, list) or not items:
        raise ValueError(key + " 必须为非空数组")
    return items


def identifier(value, seen):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9_\-\u3400-\u4dbf\u4e00-\u9fff]{1,64}", value):
        raise ValueError("ID 限1至64位汉字、英数字、下划线或短横线")
    if value in seen:
        raise ValueError("ID 重复")
    seen.add(value)
    return value


def rounded(n):
    result = n.quantize(UNIT, rounding=ROUND_HALF_UP)
    return result if result else D("0.00")


def reconcile(rows, target):
    residual = target - sum((r["rentable"] for r in rows), ZERO)
    remaining = residual
    for row in sorted(rows, key=lambda r: (-r["usable"], r["suite_id"])):
        if not remaining:
            break
        adjustment = max(remaining, -row["rentable"])
        row["adjustment"] = adjustment or ZERO
        row["rentable"] += adjustment
        remaining -= adjustment
    return residual


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return allocate(data)


def allocate(data):
    fields(data, {"building_common", "floors"}, {"declared_total", "max_load_pct"})
    building = number(data["building_common"])
    declared = rounded(number(data["declared_total"])) if "declared_total" in data else None
    limit = number(data["max_load_pct"]) if "max_load_pct" in data else None
    floor_ids, suite_ids = set(), set()
    usable_total = floor_total = ZERO
    rows = []
    for floor in records(data["floors"], "floors"):
        fields(floor, {"floor_id", "floor_common", "suites"})
        fid = identifier(floor["floor_id"], floor_ids)
        common = number(floor["floor_common"])
        suites = []
        for suite in records(floor["suites"], "suites"):
            fields(suite, {"suite_id", "usable"})
            suites.append((identifier(suite["suite_id"], suite_ids), number(suite["usable"])))
        base = sum((area for _, area in suites), ZERO)
        if not base:
            raise ValueError("每层使用面积之和须大于零")
        usable_total += base
        floor_total += common
        for sid, area in suites:
            rows.append(dict(floor_id=fid, suite_id=sid, usable=area,
                             floor_share=area * common / base,
                             augmented=area * (base + common) / base,
                             numerator=area * (base + common), denominator=base))

    augmented_total = usable_total + floor_total
    total = augmented_total + building
    for row in rows:
        # 保留分子、分母，避免循环小数在半分界点造成二次舍入。
        numerator = row.pop("numerator")
        denominator = row.pop("denominator") * augmented_total
        row.update(building_share=numerator * building / denominator,
                   adjustment=ZERO, rentable=rounded(numerator * total / denominator))
    target = rounded(total)
    residual = reconcile(rows, target)
    for row in rows:
        for key in ("usable", "floor_share", "augmented", "building_share", "adjustment"):
            row[key] = rounded(row[key])

    alerts = []
    load = (floor_total + building) * D("100")
    if limit is not None and load > limit * usable_total:
        alerts.append(dict(level="WARNING", code="LOAD_HIGH", message="公摊率超过拟议上限"))
    if declared is not None and declared != target:
        alerts.append(dict(level="CRITICAL", code="TOTAL_CONFLICT", message="申报总面积与核算值不符"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, usable_total=rounded(usable_total),
                floor_common_total=rounded(floor_total), building_common=rounded(building),
                rentable_total=target, declared_total=declared, residual=residual,
                load_pct=rounded(load / usable_total),
                max_load_pct=format(limit, "f") if limit is not None else None,
                suites=rows, alerts=alerts)


def build_demo_data():
    return dict(building_common=30, declared_total=400, max_load_pct=20, floors=[
        dict(floor_id="F1", floor_common=20, suites=[
            dict(suite_id="A", usable=100), dict(suite_id="B", usable=100),
            dict(suite_id="C", usable=100)]),
        dict(floor_id="F2", floor_common=20, suites=[dict(suite_id="D", usable=40)])])


def render_markdown(r):
    limit = r["max_load_pct"]
    declared = r["declared_total"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"政策参数为{POLICY}。面积单位为平方米。",
             "", "## 汇总", "",
             f"使用面积 {r['usable_total']}，楼层公摊合计 {r['floor_common_total']}，"
             f"整栋公摊 {r['building_common']}，可租面积 {r['rentable_total']}。",
             f"申报总面积 {declared if declared is not None else '未提供'}，尾差 {r['residual']}。",
             f"公摊率 {r['load_pct']}%，拟议上限 {limit + '%' if limit is not None else '未设置'}。",
             "", "## 分摊明细", "",
             "|楼层|套间|使用面积|楼层分摊|增广面积|整栋分摊|尾差调整|可租面积|",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    lines.extend(
        f"|`{row['floor_id']}`|`{row['suite_id']}`|{row['usable']}|{row['floor_share']}|"
        f"{row['augmented']}|{row['building_share']}|{row['adjustment']}|{row['rentable']}|"
        for row in r["suites"]
    )
    lines += ["", "## 核对提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
