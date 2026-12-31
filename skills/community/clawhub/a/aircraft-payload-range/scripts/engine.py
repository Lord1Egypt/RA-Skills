#!/usr/bin/env python3
"""航班载荷航程约束拐点，线性耗油模型。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "航班载荷航程约束拐点"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论，不用于实际配载或飞行放行。"
PARAMS = ("empty_kg", "mzfw_kg", "mtow_kg", "tank_kg", "reserve_kg", "burn_kg_per_km")
ZERO = D("0")
LIMITS = {
    "STRUCTURAL": "零燃油质量限制",
    "KNEE": "结构与起飞限制相交",
    "REDUCED": "起飞质量限制，需减载",
    "TANK": "所需燃油超过油箱容量",
    "TAKEOFF": "空载加油后超过起飞限值",
    "BOTH": "油箱与空载起飞质量均超限",
}


def decimal_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 24 位，小数最多 12 位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{key} 超出数值格式范围")
        n = value
    else:
        n = decimal_token(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不可为负")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象须且仅须包含 " + ", ".join(keys))


def display(value):
    if value is None:
        return None
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def envelope(points, structural, useful, tank, reserve, burn):
    if not isinstance(points, list) or not points:
        raise ValueError("points 须为非空数组")
    seen = set()
    previous = None
    rows = []
    for point in points:
        fields(point, ("id", "distance_km"))
        key = point["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
            raise ValueError("测点 id 格式无效")
        if key in seen:
            raise ValueError("测点 id 重复")
        seen.add(key)
        distance = number(point["distance_km"], "distance_km")
        if previous is not None and distance <= previous:
            raise ValueError("测点距离须严格递增")
        previous = distance
        # Compare fuel directly, without rounding a repeating range quotient.
        fuel = reserve + distance * burn
        remaining = useful - fuel
        if fuel > tank or remaining < ZERO:
            level, payload = "CRITICAL", None
            if fuel > tank:
                code = "BOTH" if remaining < ZERO else "TANK"
            else:
                code = "TAKEOFF"
        elif remaining < structural:
            level, code, payload = "WARNING", "REDUCED", remaining
        else:
            level, payload = "OK", structural
            code = "KNEE" if remaining == structural else "STRUCTURAL"
        rows.append(dict(id=key, distance_km=display(distance), required_fuel_kg=display(fuel),
                         max_payload_kg=display(payload), level=level, code=code))
    return rows


def calculate(data):
    with localcontext() as ctx:
        # Two inputs have at most 72 significant digits after multiplication.
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, (*PARAMS, "points"))
        empty, mzfw, mtow, tank, reserve, burn = (number(data[k], k) for k in PARAMS)
        if not ZERO < empty <= mzfw <= mtow:
            raise ValueError("要求 0 < empty_kg ≤ mzfw_kg ≤ mtow_kg")
        if tank <= ZERO or burn <= ZERO:
            raise ValueError("油箱容量与单位距离耗油须为正")
        useful = mtow - empty
        if reserve > min(tank, useful):
            raise ValueError("储备油已超油箱或空载起飞余量")
        structural = mzfw - empty
        headroom = mtow - mzfw - reserve
        available = tank - reserve
        knee = headroom / burn if headroom >= ZERO else None
        full = min(headroom, available) / burn if knee is not None else None
        rows = envelope(data["points"], structural, useful, tank, reserve, burn)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    structural_payload_kg=display(structural), takeoff_knee_km=display(knee),
                    full_payload_range_km=display(full), tank_range_km=display(available / burn),
                    max_range_km=display((min(tank, useful) - reserve) / burn), points=rows)


def render_markdown(report):
    def distance(key):
        value = report[key]
        return "零距离也无法满载" if value is None else value + " km"

    lines = [f"# {TITLE}", "", f"全部参数与限值均为{POLICY}。{NOTICE}", "",
             f"- 结构载荷上限 {report['structural_payload_kg']} kg",
             f"- 理论满载起飞质量拐点 {distance('takeoff_knee_km')}（未计油箱限制）",
             f"- 满载可达航程 {distance('full_payload_range_km')}",
             f"- 油箱限制航程 {distance('tank_range_km')}",
             f"- 空载最大可达航程 {distance('max_range_km')}", "",
             "## 载荷包线", "", "判定使用未舍入数值。所需燃油含储备油。", "",
             "|测点|距离 km|所需燃油 kg|最大载荷 kg|级别|判定|", "|---|---:|---:|---:|---|---|"]
    for row in report["points"]:
        payload = row["max_payload_kg"] or "不可达"
        lines.append(f"|{row['id']}|{row['distance_km']}|{row['required_fuel_kg']}|"
                     f"{payload}|{row['level']}|{LIMITS[row['code']]}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(empty_kg=40000, mzfw_kg=60000, mtow_kg=75000, tank_kg=25000,
                reserve_kg=3000, burn_kg_per_km=4,
                points=[dict(id=key, distance_km=d) for key, d in
                        [("近程", 900), ("拐点", 3000), ("远程", 4500),
                         ("油箱边界", 5500), ("超程", 5600)]])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在不可达测点时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(row["level"] == "CRITICAL" for row in report["points"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
