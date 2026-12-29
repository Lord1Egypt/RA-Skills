#!/usr/bin/env python3
"""单方向高峰运能、站台积聚及车辆与牵引资源核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, ROUND_CEILING, localcontext
from pathlib import Path

TITLE = "轨道交通/地铁行车间隔（Headway）、断面满载率与站台候车人群密度安全核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供运营工程辅助核算，不构成信号安全认证或最终审计结论。"
HOUR = D("3600")
PCT = D("100")
DEFAULTS = dict(load_critical_pct=120, load_extreme_pct=140,
                density_critical=2, density_extreme=3)
LINE = ("headway_sec min_headway_sec layover_sec min_layover_sec round_trip_sec "
        "train_rated_pax section_pax_h spare_pct available_sets simultaneous_sets "
        "train_peak_kw supply_limit_kw")
PLATFORM = "area_m2 alighting_pax arrivals_pax_h left_behind_pax"
COUNTS = set("train_rated_pax section_pax_h available_sets simultaneous_sets "
             "alighting_pax arrivals_pax_h left_behind_pax".split())
ALLOW_ZERO = COUNTS.difference({"train_rated_pax", "simultaneous_sets"}) | {"spare_pct", "layover_sec"}


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError("字段缺失或多余，要求 " + ", ".join(required))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 需为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(value)
    if n < 0 or (not n and key not in ALLOW_ZERO):
        raise ValueError(f"{key} 超出范围")
    if key in COUNTS and n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    return n or D(0)


def fixed(n):
    return format(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP), "f").rstrip("0").rstrip(".") or "0"


def ceiling(n):
    return n.to_integral_value(rounding=ROUND_CEILING)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, LINE.split() + ["platforms"], ["limits"])
    x = {k: number(data[k], k) for k in LINE.split()}
    overrides = data.get("limits", {})
    fields(overrides, [], DEFAULTS)
    limits = {k: number(overrides.get(k, v), k) for k, v in DEFAULTS.items()}
    if not (PCT < limits["load_critical_pct"] < limits["load_extreme_pct"]
            and limits["density_critical"] < limits["density_extreme"]):
        raise ValueError("满载率分界须大于 100%，各组阈值须严格递增")
    if x["spare_pct"] > PCT or x["round_trip_sec"] <= x["layover_sec"]:
        raise ValueError("备用率超过 100% 或周转时间未留出运行时间")
    rows = data["platforms"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("platforms 需为 1 至 1000 条记录")

    alerts = []

    def alert(code, message, platform_id=None, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, platform_id=platform_id, message=message))

    h = x["headway_sec"]
    capacity_base = HOUR * x["train_rated_pax"]
    demand = x["section_pax_h"] * h * PCT
    if demand > limits["load_extreme_pct"] * capacity_base:
        alert("LOAD_EXTREME", "断面满载率超过极限分界")
    elif demand > limits["load_critical_pct"] * capacity_base:
        alert("LOAD_CRITICAL", "断面严重超载")
    elif demand > PCT * capacity_base:
        alert("LOAD_WARN", "断面需求超过额定运能", level="WARN")
    if h < x["min_headway_sec"]:
        alert("HEADWAY_SHORT", "计划间隔低于信号最小间隔")
    if x["layover_sec"] < x["min_layover_sec"]:
        alert("LAYOVER_SHORT", "折返停留时间不足")

    active = ceiling(x["round_trip_sec"] / h)
    spare = ceiling(active * x["spare_pct"] / PCT)
    required = active + spare
    if required > x["available_sets"]:
        alert("FLEET_SHORT", "含备用的需求超过可用车组")
    if x["simultaneous_sets"] > active:
        raise ValueError("同时牵引列数超过计划上线列数")
    peak = x["simultaneous_sets"] * x["train_peak_kw"]
    if peak > x["supply_limit_kw"]:
        alert("POWER_OVER", "估算牵引峰值超过供电限值")

    platforms = []
    seen = set()
    for row in rows:
        fields(row, ["id"] + PLATFORM.split())
        pid = row["id"]
        if not isinstance(pid, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", pid) or pid in seen:
            raise ValueError("站台代号格式无效或重复")
        seen.add(pid)
        p = {k: number(row[k], k) for k in PLATFORM.split()}
        arrivals = p["arrivals_pax_h"] * h
        total = arrivals + HOUR * (p["alighting_pax"] + p["left_behind_pax"])
        area = p["area_m2"] * HOUR
        if total > limits["density_extreme"] * area:
            alert("DENSITY_EXTREME", "极度拥挤，存在踩踏及站台门挤压风险", pid)
        elif total > limits["density_critical"] * area:
            alert("DENSITY_CRITICAL", "密度超限，复核踩踏及站台门风险", pid)
        clearance = p["left_behind_pax"] * HOUR
        if clearance:
            alert("LEFT_BEHIND", "上轮未清空，有滞留乘客", pid, "WARN")
        if arrivals + clearance > capacity_base:
            alert("CLEARANCE_OVER", "候车人数超过单列额定容量，即使空车也无法按额定容量清空", pid)
        platforms.append(dict(id=pid, **{k: fixed(v) for k, v in p.items()},
                              waiting_pax=fixed(arrivals / HOUR), accumulated_pax=fixed(total / HOUR),
                              density_pax_m2=fixed(total / area)))

    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else "WARN" if alerts else "OK"
    return dict(policy=POLICY, disclaimer=NOTICE, status=status,
                limits={k: fixed(v) for k, v in limits.items()},
                inputs={k: fixed(v) for k, v in x.items()},
                capacity_pax_h=fixed(capacity_base / h), load_pct=fixed(demand / capacity_base),
                active_sets=fixed(active), spare_sets=fixed(spare), required_sets=fixed(required),
                traction_peak_kw=fixed(peak), platforms=platforms, alerts=alerts)


def build_demo_data():
    return dict(headway_sec=120, min_headway_sec=110, layover_sec=180,
                min_layover_sec=150, round_trip_sec=5400, train_rated_pax=1200,
                section_pax_h=39600, spare_pct=10, available_sets=50,
                simultaneous_sets=5, train_peak_kw=3200, supply_limit_kw=18000,
                platforms=[dict(id="P1", area_m2=600, alighting_pax=180,
                                arrivals_pax_h=6000, left_behind_pax=0),
                           dict(id="P2", area_m2=350, alighting_pax=400,
                                arrivals_pax_h=18000, left_behind_pax=100)])


def render_markdown(r):
    x, t = r["inputs"], r["limits"]
    lines = [f"# {TITLE}", "", f"**{r['status']}**　{r['disclaimer']}", "",
             f"全部阈值均为{r['policy']}。满载率严重/极限分界 {t['load_critical_pct']}% / "
             f"{t['load_extreme_pct']}%，密度 {t['density_critical']} / {t['density_extreme']} 人/㎡。",
             "", "## 单向高峰核算", "",
             f"- 间隔 {x['headway_sec']} 秒（最低 {x['min_headway_sec']}），"
             f"折返 {x['layover_sec']} 秒（最低 {x['min_layover_sec']}）。",
             f"- 运能 {r['capacity_pax_h']} 人/小时，断面需求 {x['section_pax_h']} 人/小时，"
             f"满载率 {r['load_pct']}%。",
             f"- 上线 {r['active_sets']} 列，备用 {r['spare_sets']} 列，"
             f"合计需 {r['required_sets']} 列，可用 {x['available_sets']} 列。",
             f"- 牵引峰值 {r['traction_peak_kw']} kW，限值 {x['supply_limit_kw']} kW。",
             "", "## 站台积聚", "", "|站台|净面积 ㎡|下车|间隔新增|滞留|积聚人数|密度 人/㎡|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for p in r["platforms"]:
        lines.append(f"|`{p['id']}`|{p['area_m2']}|{p['alighting_pax']}|{p['waiting_pax']}|"
                     f"{p['left_behind_pax']}|{p['accumulated_pax']}|{p['density_pax_m2']}|")
    lines += ["", "## 风险提示", ""]
    for a in r["alerts"]:
        target = "线路" if a["platform_id"] is None else f"`{a['platform_id']}`"
        lines.append(f"- **{a['level']}** {a['code']} {target}　{a['message']}")
    if not r["alerts"]:
        lines.append("未触发预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", token):
        raise ValueError("JSON 数值格式无效")
    return D(token)


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        r = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 无法读取或解析输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(r))
    return 2 if args.strict_exit and r["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
