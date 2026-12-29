#!/usr/bin/env python3
"""船舶年度碳强度评级测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "船舶年度碳强度评级测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助测算，须经专业复核，不构成最终审计或合规结论。"
ZERO = D("0")
GRAMS = D("1000000")
BANDS = ("AB", "BC", "CD", "DE")


def raw_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅支持普通十进制数，整数最多 24 位，小数最多 12 位")
    return D(token)


def number(value, key, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{key} 超出数值范围")
        n = value
    else:
        n = raw_number(str(value))
    if n < ZERO or (positive and n == ZERO):
        raise ValueError(f"{key} " + ("须为正数" if positive else "不能为负数"))
    return n or ZERO


def plain(n):
    text = format(n or ZERO, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def intensity(grams, work):
    return plain((grams / work).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象须且仅须包含 {required}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w-]{1,64}", value):
        raise ValueError("标识限 1 至 64 个文字、数字、下划线或短横线")
    return value


def fuel_totals(fuels):
    if not isinstance(fuels, list) or not 1 <= len(fuels) <= 10000:
        raise ValueError("fuels 需要 1 至 10000 条记录")
    rows, seen = [], set()
    total = ZERO
    for fuel in fuels:
        fields(fuel, "id mass_t factor")
        code = identifier(fuel["id"])
        if code in seen:
            raise ValueError("燃料记录 id 重复")
        seen.add(code)
        mass = number(fuel["mass_t"], "mass_t")
        factor = number(fuel["factor"], "factor", positive=True)
        emissions = mass * factor
        total += emissions
        rows.append(dict(id=code, mass_t=plain(mass), factor=plain(factor), co2_t=plain(emissions)))
    return rows, total


def calculate(data):
    with localcontext() as ctx:
        # 三个最多 36 位有效数字相乘，另为汇总、换算和除法预留精度。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "vessel_id year capacity_t distance_nm excluded_nm excluded_co2_t fuels bands")
    vessel = identifier(data["vessel_id"])
    year = number(data["year"], "year")
    if year != year.to_integral_value() or not D("1000") <= year <= D("9999"):
        raise ValueError("year 必须为四位整数年份")
    capacity = number(data["capacity_t"], "capacity_t", positive=True)
    distance = number(data["distance_nm"], "distance_nm", positive=True)
    excluded = number(data["excluded_nm"], "excluded_nm")
    eligible = distance - excluded
    if eligible <= ZERO:
        raise ValueError("扣除航程须小于全年航程")
    rows, total = fuel_totals(data["fuels"])
    deduction = number(data["excluded_co2_t"], "excluded_co2_t")
    corrected = total - deduction
    if corrected < ZERO:
        raise ValueError("扣除排放超过全年排放")
    fields(data["bands"], "AB BC CD DE")
    limits = [number(data["bands"][k], k, positive=True) for k in BANDS]
    if any(a >= b for a, b in zip(limits, limits[1:])):
        raise ValueError("分界值必须满足 AB < BC < CD < DE")

    work = capacity * eligible
    grams = corrected * GRAMS
    # 直接比较分子，避免显示舍入影响判级。
    margins = [limit * work - grams for limit in limits]
    index = next((i for i, margin in enumerate(margins) if margin >= ZERO), len(limits))
    rating = "ABCDE"[index]

    def boundary(i):
        if not 0 <= i < len(limits):
            return None
        gap = abs(margins[i])
        return dict(boundary=BANDS[i], gap_cii=intensity(gap, work), gap_co2_t=plain(gap / GRAMS))

    alerts = []
    if rating == "E":
        alerts.append(dict(level="CRITICAL", code="RATING_E", message="超过 DE 分界，请复核排放及改善方案。"))
    elif rating == "D":
        alerts.append(dict(level="WARNING", code="RATING_D", message="超过 CD 分界，请关注升级差距。"))
    return dict(policy=POLICY, disclaimer=NOTICE, vessel_id=vessel, year=plain(year),
                capacity_t=plain(capacity), distance_nm=plain(distance), excluded_nm=plain(excluded),
                eligible_nm=plain(eligible), work_t_nm=plain(work), fuels=rows, total_co2_t=plain(total),
                excluded_co2_t=plain(deduction), corrected_co2_t=plain(corrected),
                bands=dict(zip(BANDS, map(plain, limits))), cii=intensity(grams, work), rating=rating,
                upgrade=boundary(index - 1), downgrade=boundary(index), alerts=alerts)


def build_demo_data():
    return dict(vessel_id="DEMO-01", year=2025, capacity_t=50000, distance_nm=42000,
                excluded_nm=2000, excluded_co2_t=200,
                fuels=[dict(id="F-01", mass_t=4000, factor="3.1"),
                       dict(id="F-02", mass_t=500, factor="3.2")],
                bands=dict(AB=3, BC=4, CD=5, DE=6))


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"系数、扣除、分界和告警规则均为{r['policy']}。", "",
             f"船舶 `{r['vessel_id']}` · {r['year']} 年 · **{r['rating']} 级**", "",
             "## 排放明细", "", "|记录|燃料 t|因子 t CO₂/t|排放 t CO₂|", "|---|---:|---:|---:|"]
    lines.extend(f"|`{f['id']}`|{f['mass_t']}|{f['factor']}|{f['co2_t']}|" for f in r["fuels"])
    lines += ["", f"全年排放 {r['total_co2_t']} t，扣除 {r['excluded_co2_t']} t，修正后 {r['corrected_co2_t']} t。",
              f"全年航程 {r['distance_nm']} 海里，扣除 {r['excluded_nm']} 海里，有效航程 {r['eligible_nm']} 海里。",
              f"运力 {r['capacity_t']} t，运输功 {r['work_t_nm']} 吨海里。", "",
              "## 等级与分界", "", f"CII 为 {r['cii']} g CO₂/吨海里。等于分界时归较优等级。", "",
              "，".join(f"{k} = {v}" for k, v in r["bands"].items()), "",
              "强度差最多显示六位小数，按未舍入值判级。固定运输功时的排放差如下。", ""]
    for key, label in (("upgrade", "升级所需减排"), ("downgrade", "降级前增排余量")):
        b = r[key]
        lines.append(f"- {label} " + (f"{b['gap_co2_t']} t CO₂（距 {b['boundary']} 强度差 {b['gap_cii']}）"
                                    if b else "无相邻分界"))
    lines += ["", "## 风险提示", ""]
    lines.extend([f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"]] or ["无预警。"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", dest="sources", action="append_const", const=None, help="脱敏示例")
    source.add_argument("--input", dest="sources", action="append", type=Path, metavar="PATH",
                        help="单个 UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    if len(args.sources) != 1:
        parser.error("输入来源只能指定一次，不能重复使用 --input 或 --demo")
    path = args.sources[0]
    try:
        data = build_demo_data() if path is None else json.loads(
            path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=raw_number, parse_int=raw_number, parse_constant=raw_number)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入或输出无效，{exc}", file=sys.stderr)
        return 1
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
