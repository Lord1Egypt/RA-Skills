#!/usr/bin/env python3
"""焊接多道线能量窗口核验。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from pathlib import Path

TITLE = "焊接多道线能量窗口核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，须人工复核，不作为最终审计或工艺放行依据。"
STEP = D("0.000001")


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,39})(?:\.[0-9]{1,30})?", token):
        raise ValueError(f"{key} 须为普通十进制数，整数最多40位，小数最多30位")
    n = D(token)
    return n if n else D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, keys, where):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"{where} 字段必须恰为 {keys}")


def plain(n):
    text = format(n, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def display(n):
    return plain(n.quantize(STEP, rounding=ROUND_HALF_UP))


def compare_gap(a, b):
    # Compare gap numerators over their respective speed denominators.
    left, right = a[0] * b[1], b[0] * a[1]
    return (left < right) - (left > right)


def calculate(data):
    # Each input spans at most 40 integer and 30 fractional digits.
    # Four factors plus unit conversion fit exactly, including aligned differences.
    with localcontext() as ctx:
        ctx.prec = 384
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "min_kj_mm max_kj_mm passes", "根对象")
    low = number(data["min_kj_mm"], "min_kj_mm")
    high = number(data["max_kj_mm"], "max_kj_mm")
    if not D("0") <= low <= high:
        raise ValueError("须满足 0 ≤ min_kj_mm ≤ max_kj_mm")
    if not isinstance(data["passes"], list) or not data["passes"]:
        raise ValueError("passes 必须为非空数组")

    seen = set()
    rows, excursions = [], []
    for i, item in enumerate(data["passes"]):
        path = f"passes[{i}]"
        fields(item, "id volts amps travel_mm_min efficiency", path)
        pid = item["id"]
        if not isinstance(pid, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", pid):
            raise ValueError(f"{path}.id 格式无效")
        if pid in seen:
            raise ValueError(f"{path}.id 重复")
        seen.add(pid)

        def positive(key):
            n = number(item[key], f"{path}.{key}")
            if n <= D("0"):
                raise ValueError(f"{path}.{key} 必须大于 0")
            return n

        volts = positive("volts")
        amps = positive("amps")
        speed = positive("travel_mm_min")
        efficiency = positive("efficiency")
        if efficiency > D("1"):
            raise ValueError(f"{path}.efficiency 不得大于 1")

        power = volts * amps * efficiency
        numerator = power * D("60")
        denominator = speed * D("1000")
        lower, upper = low * denominator, high * denominator
        if numerator < lower:
            position, gap = "LOW", lower - numerator
        elif numerator > upper:
            position, gap = "HIGH", numerator - upper
        else:
            position, gap = "IN_RANGE", D("0")

        row = dict(id=pid, effective_w=display(power),
                   energy_kj_mm=display(numerator / denominator),
                   position=position, level="CRITICAL" if gap else "OK",
                   excursion_kj_mm=display(gap / denominator), rank=None)
        rows.append(row)
        if gap:
            excursions.append((gap, denominator, row))

    excursions.sort(key=cmp_to_key(compare_gap))
    for rank, (_, _, row) in enumerate(excursions, 1):
        row["rank"] = rank
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                min_kj_mm=plain(low), max_kj_mm=plain(high),
                pass_count=len(rows), critical_count=len(excursions), passes=rows)


def render_markdown(report):
    lines = [
        f"# {TITLE}", "", report["disclaimer"], "",
        f"线能量闭区间 [{report['min_kj_mm']}, {report['max_kj_mm']}] kJ/mm"
        f"（{report['policy']}）", "",
        f"共 {report['pass_count']} 道，越界 {report['critical_count']} 道。"
        "按未舍入值判定与排名，微小偏差可能显示为 0。", "",
        "|焊道|有效功率 W|线能量 kJ/mm|位置|级别|越界量 kJ/mm|越界排名|",
        "|---|---:|---:|---|---|---:|---:|",
    ]
    labels = {"LOW": "低于下限", "HIGH": "高于上限", "IN_RANGE": "窗内"}
    for row in report["passes"]:
        lines.append(f"|`{row['id']}`|{row['effective_w']}|{row['energy_kj_mm']}|"
                     f"{labels[row['position']]}|{row['level']}|"
                     f"{row['excursion_kj_mm']}|{row['rank'] or '—'}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(min_kj_mm="0.8", max_kj_mm="1.2", passes=[
        dict(id=pid, volts=25, amps=200, travel_mm_min=speed, efficiency="0.8")
        for pid, speed in (("P1", 240), ("P2", 400), ("P3", 150))
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="越界时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
