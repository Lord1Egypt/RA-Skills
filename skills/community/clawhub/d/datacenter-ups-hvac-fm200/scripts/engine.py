#!/usr/bin/env python3
"""单防护区机电清单预核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "机房 UPS 后备蓄电池容量、精密空调制冷热负荷与七氟丙烷气体灭火药剂量/泄压口核算器"
POLICY = "全部设计参数、系数和判定阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供机电清单辅助预核算，不替代注册专业人员设计签章、消防审查或最终审计。"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
DENSITY = D(950)
VENT = D("0.15")


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象应且仅应包含 {keys}")


def number(value, key, kind="+"):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 十进制格式错误")
    n = D(value)
    if (not n.is_finite() or n < ZERO or n >= D("1000000000")
            or n.as_tuple().exponent < -6 or (not n and kind not in ("zero", "count"))):
        raise ValueError(f"{key} 超出范围或精度")
    if kind == "ratio" and n > ONE:
        raise ValueError(f"{key} 不得超过 1")
    if kind == "count" and n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须为整数")
    return n or ZERO


def read_group(obj, schema):
    fields(obj, " ".join(schema))
    return [number(obj[k], k, kind) for k, kind in schema.items()]


def display(n):
    if not n:
        return "0"
    # 小于 1 的量至少保留 12 位有效数字，避免正需求显示成零。
    quantum = ONE.scaleb(min(-12, n.adjusted() - 11))
    rounded = n.quantize(quantum, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def metrics(**values):
    return {k: display(v) for k, v in values.items()}


def power(load, ups, battery, alerts):
    fields(ups, "mode units unit_kva unit_kw pf")
    mode = ups["mode"]
    count = number(ups["units"], "units", "count")
    kva = number(ups["unit_kva"], "unit_kva")
    kw = number(ups["unit_kw"], "unit_kw")
    pf = number(ups["pf"], "pf", "ratio")
    if kw > kva:
        raise ValueError("单机 kW 不得大于 kVA")
    if mode == "2N":
        if count % D(2):
            raise ValueError("2N 必须等分两路")
        active = count / D(2)
    elif mode == "N+1":
        active = max(ZERO, count - ONE)
    else:
        raise ValueError("mode 仅支持 N+1 或 2N")
    if active * kva * pf < load:
        alerts.append(("UPS_KVA", "冗余后视在功率不足"))
    if active * kw < load:
        alerts.append(("UPS_KW", "冗余后有功功率不足"))
    minutes, voltage, efficiency, dod, temp, ah, strings = read_group(battery, dict(
        minutes="+", dc_v="+", efficiency="ratio", dod="ratio", temp_factor="ratio",
        string_ah="+", strings="count"))
    # 2N 两路各自承担全负载。用商和余数求最小串数，避免舍入跨界。
    demand = load * D(1000) * minutes
    factor = D(60) * voltage * efficiency * dod * temp
    required, remainder = divmod(demand, factor * ah)
    if remainder:
        required += ONE
    if strings < required:
        alerts.append(("BATTERY", "单组电池并联串数不足"))
    return dict(mode=mode, **metrics(
        active_units=active, required_kva=load / pf, available_kva=active * kva,
        available_kw=active * kw, required_ah=demand / factor, installed_ah=strings * ah,
        required_strings=required, installed_strings=strings,
        autonomy_min=strings * ah * factor / (load * D(1000))))


def cooling(load, obj, alerts):
    ups, light, wall, people, margin, units, capacity, shr = read_group(obj, dict(
        ups_kw="zero", lighting_kw="zero", envelope_kw="zero", occupants_kw="zero",
        margin_pct="zero", units="count", unit_kw="+", shr="ratio"))
    sensible = load + ups + light + wall + people
    target = sensible * (ONE + margin / HUNDRED)
    available = max(ZERO, units - ONE) * capacity
    if available * shr < target:
        alerts.append(("HVAC", "空调停一台后显冷量不足"))
    return metrics(sensible_kw=sensible, target_kw=target, required_total_kw=target / shr,
                   available_total_kw=available, available_sensible_kw=available * shr)


def fire_check(obj, alerts):
    keys = "volume_m3 concentration_pct altitude_k vapor_m3_kg discharge_s pressure_pa vent_m2"
    fields(obj, keys + " cylinders")
    v, c, k, s, seconds, pressure, vent = [
        number(obj[key], key, "zero" if key == "vent_m2" else "+") for key in keys.split()]
    if c >= HUNDRED:
        raise ValueError("concentration_pct 必须小于 100")
    cylinders = obj["cylinders"]
    if not isinstance(cylinders, list) or len(cylinders) > 1000:
        raise ValueError("cylinders 须为不超过 1000 项的数组")
    seen = set()
    rows = []
    usable = ZERO
    for row in cylinders:
        fields(row, "id liters fill_kg residual_kg")
        label = row["id"]
        if (not isinstance(label, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", label)
                or label.upper() in seen):
            raise ValueError("瓶号无效或重复")
        seen.add(label.upper())
        liters = number(row["liters"], "liters")
        fill = number(row["fill_kg"], "fill_kg", "zero")
        residual = number(row["residual_kg"], "residual_kg", "zero")
        if residual > fill:
            raise ValueError("剩余量超过充装量")
        usable += fill - residual
        if fill * D(1000) > DENSITY * liters:
            alerts.append(("DENSITY", f"{label} 充装密度超限"))
        rows.append(dict(id=label, **metrics(density_kg_m3=fill * D(1000) / liters)))
    numerator, denominator = k * v * c, s * (HUNDRED - c)
    if usable * denominator < numerator:
        alerts.append(("AGENT", "可喷放药量不足"))
    # 正数交叉相乘后平方，判定不依赖开方或除法的近似值。
    flow_num = max(numerator, usable * denominator)
    flow_den = denominator * seconds
    if (vent * flow_den) ** 2 * pressure < (VENT * flow_num) ** 2:
        alerts.append(("VENT", "有效泄压面积不足"))
    return dict(cylinders=rows, **metrics(
        required_kg=numerator / denominator, usable_kg=usable, density_limit_kg_m3=DENSITY,
        flow_kg_s=flow_num / flow_den, vent_factor=VENT,
        required_vent_m2=VENT * flow_num / (flow_den * pressure.sqrt()), installed_vent_m2=vent))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        fields(data, "it_kw ups battery hvac fire")
        load = number(data["it_kw"], "it_kw")
        alerts = []
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, it_kw=display(load),
                    power=power(load, data["ups"], data["battery"], alerts),
                    cooling=cooling(load, data["hvac"], alerts),
                    fire=fire_check(data["fire"], alerts),
                    alerts=[dict(level="CRITICAL", code=c, message=m) for c, m in alerts])


def build_demo_data():
    return dict(it_kw=36, ups=dict(mode="N+1", units=3, unit_kva=20, unit_kw=18, pf="0.9"),
                battery=dict(minutes=60, dc_v=384, efficiency="0.94", dod="0.8",
                             temp_factor="0.95", string_ah=100, strings=1),
                hvac=dict(ups_kw=2, lighting_kw=1, envelope_kw=2, occupants_kw="0.5",
                          margin_pct=10, units=3, unit_kw=26, shr="0.9"),
                fire=dict(volume_m3=240, concentration_pct=8, altitude_k=1, vapor_m3_kg="0.14",
                          discharge_s=8, pressure_pa=1200, vent_m2="0.05",
                          cylinders=[dict(id=label, liters=90, fill_kg=75, residual_kg=1)
                                     for label in ("A", "B")]))


def render_markdown(r):
    lines = ["# " + TITLE, "", POLICY, "", NOTICE, "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未发现超限项。")
    p, h, f = r["power"], r["cooling"], r["fire"]
    lines += ["", f"## 电源与电池（{p['mode']}，IT 负荷 {r['it_kw']} kW）", "",
              f"可用 {p['active_units']} 台，有功 {p['available_kw']} kW，"
              f"视在功率 {p['available_kva']} kVA，需求 {p['required_kva']} kVA。",
              f"每组需要 {p['required_ah']} Ah，至少 {p['required_strings']} 串，"
              f"实配 {p['installed_strings']} 串共 {p['installed_ah']} Ah，预计 {p['autonomy_min']} 分钟。",
              "", "## 空调 N+1（kW）", "",
              f"显热 {h['sensible_kw']}，含余量需 {h['target_kw']}，可用显冷量 {h['available_sensible_kw']}。",
              f"总冷量需求 {h['required_total_kw']}，可用 {h['available_total_kw']}。",
              "", "## 七氟丙烷", "",
              f"需药 {f['required_kg']} kg，可喷放 {f['usable_kg']} kg，核算流量 {f['flow_kg_s']} kg/s。",
              f"泄压系数 {f['vent_factor']}，需 {f['required_vent_m2']} m²，实配 {f['installed_vent_m2']} m²。",
              "", f"充装密度上限 {f['density_limit_kg_m3']} kg/m³。", "",
              "|瓶号|密度 kg/m³|", "|---|---:|"]
    lines.extend(f"|{row['id']}|{row['density_kg_m3']}|" for row in f["cylinders"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=D, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print("[ERROR] 输入无效", exc, file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
