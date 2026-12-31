#!/usr/bin/env python3
"""多工位缺陷重叠良率核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "多工位缺陷重叠良率核算"
NOTICE = "仅作辅助核算，不作为最终审计或放行依据。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
HUNDRED = D("100")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅允许普通十进制数")
    if len(token) > 64:
        raise ValueError("数字超过 64 字符")
    return D(token)


def load_data(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 须为十进制数")
    n = parse_number(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n.as_tuple().exponent > 0 or len(format(n, "f")) > 64:
        raise ValueError(f"{field} 须为非负普通十进制数，最多 64 字符")
    return n if n else ZERO


def count(value, field):
    n = number(value, field)
    if n != n.to_integral_value():
        raise ValueError(f"{field} 必须为整数件")
    return n.quantize(D("1"), rounding=ROUND_HALF_UP)


def ids(values):
    if not isinstance(values, list) or not 1 <= len(values) <= 12:
        raise ValueError("缺陷列表须有 1 至 12 项")
    for name in values:
        if not isinstance(name, str) or not re.fullmatch(r"[\w-]{1,32}", name):
            raise ValueError("缺陷 ID 仅允许字母、数字、下划线和短横线，长度 1 至 32")
    if len(set(values)) != len(values):
        raise ValueError("缺陷 ID 重复")
    return tuple(sorted(values))


def read_cells(names, rows):
    if not isinstance(rows, list) or len(rows) != (1 << len(names)) - 1:
        raise ValueError("须列出全部非空交集，含零件数组合")
    cells = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"defects", "count"}:
            raise ValueError("交集行须含且仅含 defects 和 count")
        key = ids(row["defects"])
        if not set(key).issubset(names) or key in cells:
            raise ValueError("交集含未知缺陷或组合重复")
        cells[key] = count(row["count"], "count")
    return cells


def calculate(data):
    with localcontext() as ctx:
        # 64 字符输入，留足百分比交叉乘法及最后一次舍入的精度。
        ctx.prec = 144
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    required = {"lot_size", "defects", "intersections"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"min_yield_pct"}:
        raise ValueError("须提供 lot_size、defects、intersections，仅可增设 min_yield_pct")
    lot = count(data["lot_size"], "lot_size")
    if not lot:
        raise ValueError("批量必须为正")
    minimum = number(data["min_yield_pct"], "min_yield_pct") if "min_yield_pct" in data else None
    if minimum is not None and minimum > HUNDRED:
        raise ValueError("良率下限不能超过 100%")
    names = ids(data["defects"])
    inclusive = read_cells(names, data["intersections"])
    alerts = []
    report = dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, lot_size=str(lot),
                  min_yield_pct=None if minimum is None else format(minimum, "f"),
                  alerts=alerts, result=None)

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))
        return report

    # 每个已确定的互斥格只从其各非空真子集扣一次。
    exclusive = inclusive.copy()
    ordered = sorted(inclusive, key=lambda key: (-len(key), key))
    for key in ordered:
        units = exclusive[key]
        if units < ZERO:
            return critical("NEGATIVE_EXCLUSIVE", f"互斥格 {'、'.join(key)} 为 {units} 件")
        if units:
            for size in range(1, len(key)):
                for subset in combinations(key, size):
                    exclusive[subset] -= units

    union = sum(exclusive.values(), ZERO)
    if union > lot:
        return critical("UNION_EXCEEDS_LOT", f"缺陷并集 {union} 件超过批量 {lot} 件")
    good = lot - union
    pct = (good * HUNDRED / lot).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    ranked = sorted(names, key=lambda name: (-exclusive[(name,)], name))
    report["result"] = dict(
        union_count=str(union), first_pass_good=str(good), yield_pct=str(pct),
        patterns=[dict(defects=list(k), inclusive=str(inclusive[k]), exclusive=str(exclusive[k]))
                  for k in ordered],
        ranking=[dict(defect=name, recovered_units=str(exclusive[(name,)])) for name in ranked])
    if minimum is not None and good * HUNDRED < minimum * lot:
        critical("LOW_YIELD", "未舍入直通良率低于拟议下限")
    return report


def build_demo_data():
    return dict(lot_size=1000, defects=["划痕", "毛刺", "偏位"], min_yield_pct="95",
                intersections=[
                    dict(defects=["划痕"], count=40), dict(defects=["毛刺"], count=34),
                    dict(defects=["偏位"], count=20), dict(defects=["划痕", "毛刺"], count=18),
                    dict(defects=["划痕", "偏位"], count=6), dict(defects=["毛刺", "偏位"], count=3),
                    dict(defects=["划痕", "偏位", "毛刺"], count=2)])


def render_markdown(report):
    minimum = report["min_yield_pct"]
    limit = "未设置" if minimum is None else minimum + "%"
    lines = [f"# {TITLE}", "", NOTICE, "", f"批量 {report['lot_size']} 件，良率下限 {limit}（{POLICY}）。",
             "", "## 核查提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** `{alert['code']}` {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    result = report["result"]
    if result is None:
        return "\n".join(lines + ["", "数量冲突，暂停良率核算和排名。"])
    lines += ["", "## 首检结果", "",
              f"缺陷并集 {result['union_count']} 件，首检合格 {result['first_pass_good']} 件，"
              f"直通良率 {result['yield_pct']}%。", "", "## 单项消缺排名", "",
              "假设其他缺陷不变，仅该项独有的缺陷件可转为合格。", "",
              "|缺陷|可恢复件数|", "|---|---:|"]
    for row in result["ranking"]:
        lines.append(f"|{row['defect']}|{row['recovered_units']}|")
    lines += ["", "## 交集复核", "", "|缺陷组合|包含交集件数|互斥件数|", "|---|---:|---:|"]
    for row in result["patterns"]:
        lines.append(f"|{'、'.join(row['defects'])}|{row['inclusive']}|{row['exclusive']}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_data(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
