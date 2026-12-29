#!/usr/bin/env python3
"""按站点和因子审计整点监测数据。"""

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "水质/废气/噪声在线监测因子超标倍数计算、数据有效率与缺失率合规审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助筛查，不构成最终审计结论或行政认定。"
UNITS = {"COD": "mg/L", "NH3-N": "mg/L", "pH": "无量纲", "SO2": "mg/m³",
         "NOx": "mg/m³", "PM": "mg/m³", "dB": "dB"}
HOUR = timedelta(hours=1)
ZERO = D("0")
HUNDRED = D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, name, empty=False):
    if not isinstance(value, list) or (not empty and not value):
        raise ValueError(f"{name} 应为{'可空' if empty else '非空'}数组")
    return value


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,9})?", str(value)):
        raise ValueError(f"{key} 需用普通十进制，整数最多12位，小数最多9位")
    n = D(value)
    if n < ZERO:
        raise ValueError(f"{key} 不可为负")
    return n or ZERO


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def rounded(n):
    return format(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP), "f")


def hour(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:00", text):
        raise ValueError("时间必须为 YYYY-MM-DDTHH:00")
    return datetime.fromisoformat(text)


def bounds(row):
    name = row["factor"]
    if not isinstance(name, str) or name not in UNITS:
        raise ValueError("未知因子")
    fields(row, "factor readings upper" + (" lower" if name == "pH" else ""))
    high = number(row["upper"], "upper")
    low = number(row["lower"], "lower") if name == "pH" else None
    if not high or (low is not None and not low < high <= D("14")):
        raise ValueError("上限须为正，pH 须满足 0 ≤ 下限 < 上限 ≤ 14")
    return low, high


def audit_factor(row, start, end, expected, floor, stuck):
    low, high = bounds(row)
    name = row["factor"]
    violations, episodes, constants = [], [], []
    previous = last_value = None
    valid = repeat = streak = ZERO

    for point in array(row["readings"], "readings", empty=True):
        fields(point, "time value")
        stamp = point["time"]
        current = hour(stamp)
        if not start <= current < end or (previous is not None and current <= previous):
            raise ValueError(f"{name} 时间越界、重复或逆序")
        if previous is None or current - previous != HOUR or point["value"] is None:
            repeat = streak = ZERO
            last_value = None
        previous = current
        if point["value"] is None:
            continue

        value = number(point["value"], "value")
        if low is not None and value > D("14"):
            raise ValueError("pH 读数超出支持范围 0 至 14")
        valid += 1
        if last_value != value:
            repeat = ZERO
            repeat_start = stamp
        repeat += 1
        last_value = value
        if repeat == stuck:
            constants.append(dict(start=repeat_start, value=plain(value)))
        if repeat >= stuck:
            constants[-1].update(end=stamp, hours=int(repeat))

        if value > high:
            direction, delta = "HIGH", value - high
        elif low is not None and value < low:
            direction, delta = "LOW", low - value
        else:
            streak = ZERO
            continue
        violations.append(dict(time=stamp, value=plain(value), direction=direction,
                               deviation=plain(delta),
                               exact_ratio=f"{plain(delta)}/{plain(high)}" if low is None else None,
                               multiple=rounded(delta / high) if low is None else None))
        streak += 1
        if streak == 2:
            episodes.append(dict(start=violations[-2]["time"]))
        if streak >= 2:
            episodes[-1].update(end=stamp, hours=int(streak))

    missing = expected - valid
    alerts = []
    if valid * HUNDRED < expected * floor:
        alerts.append("LOW_VALIDITY")
    elif missing:
        alerts.append("MISSING")
    if violations:
        alerts.append("EXCEED")
    if episodes:
        alerts.append("CONSECUTIVE")
    if constants:
        alerts.append("CONSTANT")
    status = "CRITICAL" if set(alerts) - {"MISSING"} else "WARNING" if alerts else "OK"
    return dict(factor=name, unit=UNITS[name], lower=None if low is None else plain(low),
                upper=plain(high), valid_hours=int(valid), missing_hours=int(missing),
                validity_pct=rounded(valid * HUNDRED / expected),
                missing_pct=rounded(missing * HUNDRED / expected),
                exceed_hours=len(violations), violations=violations, episodes=episodes,
                constants=constants, alerts=alerts, status=status)


def worst(rows):
    return max((r["status"] for r in rows), key=("OK", "WARNING", "CRITICAL").index)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "start end stations", "floor_pct constant_hours")
        start, end = hour(data["start"]), hour(data["end"])
        if end <= start:
            raise ValueError("结束时间须晚于开始时间")
        expected = D((end - start) // HOUR)
        floor = number(data.get("floor_pct", 75), "floor_pct")
        stuck = number(data.get("constant_hours", 3), "constant_hours")
        if not ZERO < floor <= HUNDRED or stuck < 2 or stuck != stuck.to_integral_value():
            raise ValueError("有效率底线应在 (0,100]，恒值小时数须为至少 2 的整数")
        stations, seen = [], set()
        for station in array(data["stations"], "stations"):
            fields(station, "id factors")
            sid = station["id"]
            if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", sid):
                raise ValueError("站点代号格式无效")
            if sid in seen:
                raise ValueError("站点代号重复")
            seen.add(sid)
            factors, names = [], set()
            for row in array(station["factors"], "factors"):
                fields(row, "factor readings upper", "lower")
                result = audit_factor(row, start, end, expected, floor, stuck)
                if result["factor"] in names:
                    raise ValueError("站内因子重复")
                names.add(result["factor"])
                factors.append(result)
            stations.append(dict(id=sid, status=worst(factors), factors=factors))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start=data["start"],
                    end=data["end"], expected_hours=int(expected), floor_pct=plain(floor),
                    constant_hours=int(stuck), consecutive_hours=2,
                    status=worst(stations), stations=stations)


def build_demo_data():
    def series(name, upper, values, **extra):
        readings = [dict(time=f"2026-01-01T{i:02d}:00", value=v) for i, v in enumerate(values)]
        return dict(factor=name, upper=upper, readings=readings, **extra)

    return dict(start="2026-01-01T00:00", end="2026-01-01T04:00", stations=[
        dict(id="A", factors=[series("COD", 50, [48, 55, 60, 50]),
                              series("pH", 9, ["5.9", 6, 9, "9.1"], lower=6)]),
        dict(id="B", factors=[series("SO2", 35, [12, 12, 12, 15]),
                              series("PM", 10, [7, None, 8])]),
        dict(id="C", factors=[series("dB", 60, [51, 54, 55])]),
        dict(id="D", factors=[series("NH3-N", 5, [2, 3, 4, 5])])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"所有阈值均为{POLICY}。有效率底线 {r['floor_pct']}%，"
             f"恒值阈值 {r['constant_hours']} 小时，连续超标阈值 2 小时。",
             f"审计区间 [{r['start']}, {r['end']})，每因子应采 {r['expected_hours']} 小时。"
             f"总体 **{r['status']}**。"]
    for s in r["stations"]:
        lines += ["", f"## 站点 {s['id']} · {s['status']}", "",
                  "|因子|单位|限值|有效小时|缺失小时|有效率|缺失率|超标小时|状态|告警|",
                  "|---|---|---|---:|---:|---:|---:|---:|---|---|"]
        for f in s["factors"]:
            limit = ("≤" if f["lower"] is None else f["lower"] + " 至 ") + f["upper"]
            lines.append(f"|{f['factor']}|{f['unit']}|{limit}|{f['valid_hours']}|{f['missing_hours']}|"
                         f"{f['validity_pct']}%|{f['missing_pct']}%|{f['exceed_hours']}|"
                         f"{f['status']}|{', '.join(f['alerts']) or '无'}|")
        lines.append("")
        for f in s["factors"]:
            for v in f["violations"]:
                side = "高于上限" if v["direction"] == "HIGH" else "低于下限"
                ratio = f"，超标倍数 {v['exact_ratio']} ≈ {v['multiple']}" if v["multiple"] else ""
                lines.append(f"- {f['factor']} {v['time']} 读数 {v['value']}，{side} {v['deviation']}{ratio}")
            for key, label in (("episodes", "连续超标"), ("constants", "恒值异常")):
                for run in f[key]:
                    value = f"，读数 {run['value']}" if key == "constants" else ""
                    lines.append(f"- {f['factor']} {label} {run['start']} 至 {run['end']}，"
                                 f"{run['hours']} 小时{value}")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("不允许非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_int=str, parse_float=str,
                              parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
