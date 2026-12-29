#!/usr/bin/env python3
"""文旅景区空间及公共设施承载量辅助测算。"""

import argparse
import json
import re
import sys
from decimal import (Context, Decimal as D, DecimalException, DivisionByZero,
                     InvalidOperation, Overflow, ROUND_HALF_UP, localcontext)
from pathlib import Path

TITLE = "文旅景区空间承载量（LB/T 034）、有效可游面积剥离与五大公共设施短板核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅作辅助测算，不构成最终审计或核定限流依据。"
FACILITIES = {"parking": "停车位", "visitor_center": "游客中心",
              "restrooms": "卫生间", "dining": "餐位", "shuttle": "接驳运力"}
EXCLUSIONS = ("water", "restricted", "green", "admin")
ZERO, HUNDRED = D("0"), D("100")
WARN, RED = D("80"), D("100")


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象字段须恰为 " + ", ".join(keys))


def number(value, key, *, positive=False, whole=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,4})?", raw):
        raise ValueError(f"{key} 格式或位数无效")
    n = D(raw)
    if n < ZERO or (positive and not n) or (whole and n != n.to_integral_value()):
        raise ValueError(f"{key} 数值越界或计数非整数")
    return n if n else ZERO


def fixed(n):
    return format(n.normalize(), "f") if n else "0"


def display(n):
    return format(n.quantize(D("0.0001"), rounding=ROUND_HALF_UP), "f")


def space(zones):
    if not isinstance(zones, list) or not 1 <= len(zones) <= 64:
        raise ValueError("zones 须为 1 至 64 个分区")
    seen, rows = set(), []
    gross = excluded = numerator = ZERO
    denominator = D("1")
    for zone in zones:
        fields(zone, ("id", "gross_area", *EXCLUSIONS, "per_capita_area"))
        key = zone["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", key):
            raise ValueError("分区 id 格式无效")
        if key in seen:
            raise ValueError("分区 id 重复")
        seen.add(key)
        area = number(zone["gross_area"], "gross_area", positive=True)
        unit = number(zone["per_capita_area"], "per_capita_area", positive=True)
        cuts = {k: number(zone[k], k) for k in EXCLUSIONS}
        removed = sum(cuts.values(), ZERO)
        if removed > area:
            raise ValueError(f"{key} 剥离面积超过总面积")
        net = area - removed
        gross += area
        excluded += removed
        # 通分后再比较，避免循环小数累加使临界点漂移。
        numerator = numerator * unit + net * denominator
        denominator *= unit
        rows.append(dict(id=key, gross_area=fixed(area),
                         **{k: fixed(v) for k, v in cuts.items()},
                         non_tourable_area=fixed(removed), effective_area=fixed(net),
                         per_capita_area=fixed(unit), c_inst=display(net / unit)))
    return rows, gross, excluded, numerator, denominator


def load_record(visitors, limit, denominator):
    scaled = visitors * denominator * HUNDRED
    if not limit:
        return dict(visitors=fixed(visitors), load_pct=None,
                    level="CRITICAL" if visitors else "OK")
    level = "CRITICAL" if scaled >= limit * RED else "WARN" if scaled >= limit * WARN else "OK"
    return dict(visitors=fixed(visitors), load_pct=display(scaled / limit), level=level)


def calculate(data):
    # 64 个至多 14 位有效数字的分母相乘，另留求和、周转及阈值比较余量。
    # 独立上下文允许循环小数舍入，不继承调用方的指数范围或异常设置。
    ctx = Context(prec=1100, rounding=ROUND_HALF_UP, Emin=-999999, Emax=999999,
                  clamp=0, traps=[InvalidOperation, DivisionByZero, Overflow])
    with localcontext(ctx):
        fields(data, ("zones", "daily_turnover", "facilities", "current", "peak"))
        rows, gross, excluded, num, den = space(data["zones"])
        turnover = number(data["daily_turnover"], "daily_turnover", positive=True)
        current = number(data["current"], "current", whole=True)
        peak = number(data["peak"], "peak", whole=True)
        if peak < current:
            raise ValueError("peak 不得低于 current")
        fields(data["facilities"], FACILITIES)
        capacities, facilities = {}, {}
        for key in FACILITIES:
            item = data["facilities"][key]
            fields(item, ("units", "visitors_per_unit"))
            count = number(item["units"], key + ".units", whole=True)
            factor = number(item["visitors_per_unit"], key + ".visitors_per_unit", positive=True)
            capacities[key] = count * factor
            facilities[key] = dict(units=fixed(count), visitors_per_unit=fixed(factor),
                                   capacity=fixed(capacities[key]))
        minimum = min(capacities.values())
        ties = [k for k, v in capacities.items() if v == minimum]
        limit = min(num, minimum * den)
        binding = (["space"] if limit == num else []) + (ties if limit == minimum * den else [])
        loads = {k: load_record(v, limit, den) for k, v in (("current", current), ("peak", peak))}
        return dict(policy=POLICY, disclaimer=DISCLAIMER, warn_pct=fixed(WARN),
                    critical_pct=fixed(RED), zones=rows, gross_area=fixed(gross),
                    non_tourable_area=fixed(excluded), effective_area=fixed(gross - excluded),
                    daily_turnover=fixed(turnover), c_inst=display(num / den),
                    c_day=display(num * turnover / den), facilities=facilities,
                    facility_min=fixed(minimum), bottlenecks=ties, binding=binding,
                    effective_inst=display(limit / den), loads=loads,
                    level=loads["peak"]["level"])


def build_demo_data():
    return dict(zones=[
        dict(id="A", gross_area=6000, water=500, restricted=200, green=200, admin=100,
             per_capita_area=10),
        dict(id="B", gross_area=3600, water=0, restricted=300, green=300, admin=0,
             per_capita_area=6)],
        daily_turnover="2.5", current=640, peak=820,
        facilities={k: dict(units=n, visitors_per_unit=f) for k, (n, f) in zip(
            FACILITIES, [(300, 3), (10, 100), (40, 20), (250, 4), (20, 45)])})


def render_markdown(r):
    names = dict(FACILITIES, space="空间")
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数与阈值均为{POLICY}。黄色 WARN ≥ {r['warn_pct']}%，红色 CRITICAL ≥ "
             f"{r['critical_pct']}%。按未舍入值判级。", "",
             f"## 客流预警 · {r['level']}", "",
             f"综合瞬时容量 {r['effective_inst']} 人，限制因素为"
             + "、".join(names[k] for k in r["binding"]) + "。", "",
             "|时点|在园人数|负荷率|提示|", "|---|---:|---:|---|"]
    labels = {"OK": "OK 正常", "WARN": "WARN 黄色预警", "CRITICAL": "CRITICAL 红色限流预警"}
    for key, title in (("current", "实时"), ("peak", "峰值")):
        item = r["loads"][key]
        pct = item["load_pct"] + "%" if item["load_pct"] is not None else "零容量，未定义"
        lines.append(f"|{title}|{item['visitors']}|{pct}|{labels[item['level']]}|")
    lines += ["", "## 空间核算（平方米）", "",
              "|分区|总面积|水域|禁入|绿地|管理|有效面积|人均面积|瞬时人数|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for z in r["zones"]:
        lines.append("|" + "|".join(z[k] for k in ("id", "gross_area", *EXCLUSIONS,
                                                    "effective_area", "per_capita_area", "c_inst")) + "|")
    lines += ["", f"总面积 {r['gross_area']}，剥离 {r['non_tourable_area']}，"
              f"有效面积 {r['effective_area']}。空间瞬时 {r['c_inst']} 人，"
              f"日周转 {r['daily_turnover']} 次，空间日容量 {r['c_day']} 人次。", "",
              "## 公共设施", "", "|设施|单元数|每单元折算人数|瞬时容量|", "|---|---:|---:|---:|"]
    for k, f in r["facilities"].items():
        lines.append(f"|{names[k]}|{f['units']}|{f['visitors_per_unit']}|{f['capacity']}|")
    lines += ["", "设施短板为" + "、".join(names[k] for k in r["bottlenecks"])
              + f"，容量 {r['facility_min']} 人。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="红色预警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=str, parse_float=str,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读、编码错误或数据超限", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
