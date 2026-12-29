#!/usr/bin/env python3
"""冷站同步测点与合同节能量辅助核验。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "智慧建筑暖通冷机 COP/EER、冷却塔逼近度与 IPMVP 节能基线核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，不构成最终审计、IPMVP 认证或结算依据。"
DEFAULTS = dict(chiller_cop_min="4", plant_cop_min="3", chilled_dt_min="3",
                approach_max="5", condenser_dt_max="6")
SENSORS = ("flow_m3_h", "supply_c", "return_c", "chiller_kw", "pump_kw", "tower_kw",
           "tower_out_c", "wet_bulb_c", "condenser_out_c")
MV_KEYS = ("baseline_kwh", "report_kwh", "base_cdd", "report_cdd", "kwh_per_cdd",
           "base_load", "report_load", "kwh_per_load", "yuan_per_kwh", "kg_co2_per_kwh")
ZERO = D("0")
CP = D("4.186")
RHO = D("1000")
SECONDS = D("3600")
RT_KW = D("3.51685284")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 格式错误，限整数部分12位、小数6位")
    n = D(value)
    low, high = ZERO, D("999999999999.999999")
    if key.endswith("_c"):
        low, high = (D("-80") if key == "wet_bulb_c" else ZERO), D("100")
    if not low <= n <= high or (positive and not n):
        raise ValueError(f"{key} 超出范围")
    return n or ZERO


def fixed(n, step="0.000001"):
    rounded = n.quantize(D(step), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, "f")


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 整秒")
    try:
        datetime.fromisoformat(value[:-1])
    except ValueError:
        raise ValueError("日期或时间无效") from None
    return value


def verify(mv, alerts):
    fields(mv, ("option", "start", "end", *MV_KEYS))
    if mv["option"] not in ("B", "C"):
        raise ValueError("option 限 B 或 C")
    start, end = timestamp(mv["start"]), timestamp(mv["end"])
    if start >= end:
        raise ValueError("报告期起止顺序错误")
    v = {k: number(mv[k], k, k == "baseline_kwh") for k in MV_KEYS}
    weather = (v["report_cdd"] - v["base_cdd"]) * v["kwh_per_cdd"]
    load = (v["report_load"] - v["base_load"]) * v["kwh_per_load"]
    adjusted = v["baseline_kwh"] + weather + load
    if adjusted < ZERO:
        raise ValueError("调整后基线不能为负")
    savings = adjusted - v["report_kwh"]
    if savings < ZERO:
        alerts.append(dict(level="WARNING", code="NEGATIVE_SAVINGS", id=None,
                           message="报告期用电超过调整后基线"))
    return dict(option=mv["option"], start=start, end=end,
                baseline_kwh=fixed(v["baseline_kwh"]), report_kwh=fixed(v["report_kwh"]),
                weather_adjustment_kwh=fixed(weather), load_adjustment_kwh=fixed(load),
                adjusted_kwh=fixed(adjusted), savings_kwh=fixed(savings),
                savings_yuan=fixed(savings * v["yuan_per_kwh"], "0.01"),
                reduction_kg_co2=fixed(savings * v["kg_co2_per_kwh"]))


def sample(row, limits, alerts):
    rid = row["id"]

    def flag(code, message, level="WARNING"):
        alerts.append(dict(level=level, code=code, id=rid, message=message))

    v = {k: number(row[k], k) if row.get(k) is not None else None for k in SENSORS}
    missing = [k for k in SENSORS if v[k] is None]
    if missing:
        flag("SENSOR_GAP", "缺测 " + ", ".join(missing))

    def difference(hot, cold):
        if v[hot] is None or v[cold] is None:
            return None
        if v[hot] < v[cold]:
            raise ValueError(f"{rid} 温度次序错误 {hot} < {cold}")
        return v[hot] - v[cold]

    dt = difference("return_c", "supply_c")
    approach = difference("tower_out_c", "wet_bulb_c")
    condenser = difference("condenser_out_c", "tower_out_c")
    if approach is not None and approach > limits["approach_max"]:
        flag("HIGH_APPROACH", "冷却塔逼近度偏高，复核散热与填料结垢")
    if condenser is not None and condenser > limits["condenser_dt_max"]:
        flag("HIGH_CONDENSER_DT", "冷凝器温差偏高，排查水量不足或换热器污垢")

    flow, chiller = v["flow_m3_h"], v["chiller_kw"]
    powers = (chiller, v["pump_kw"], v["tower_kw"])
    plant = None if None in powers else sum(powers, ZERO)
    if flow == ZERO:
        flag("ZERO_FLOW", "无流量，暂停能效判断")
    if chiller == ZERO:
        flag("ZERO_CHILLER_POWER", "冷机功率为零，暂停能效判断")
    if plant == ZERO:
        flag("ZERO_PLANT_POWER", "全站功率为零")
    # 保留以 kJ/h 计的分子，避免先除后乘导致边界误判。
    heat = None if flow is None or dt is None else CP * RHO * flow * dt
    cooling = None if heat is None else heat / SECONDS
    cop = total_cop = eer = kw_rt = None
    if heat is not None and flow and chiller:
        if dt < limits["chilled_dt_min"]:
            flag("LOW_DELTA_T", "冷冻水温差低于下限", "CRITICAL")
        cop = heat / (SECONDS * chiller)
        if heat < limits["chiller_cop_min"] * SECONDS * chiller:
            flag("LOW_CHILLER_COP", "冷机 COP 低于下限", "CRITICAL")
        if plant:
            total_cop = heat / (SECONDS * plant)
            eer = heat * D("12") / (SECONDS * plant * RT_KW)
            if heat:
                kw_rt = plant * SECONDS * RT_KW / heat
            if heat < limits["plant_cop_min"] * SECONDS * plant:
                flag("LOW_PLANT_COP", "全站 COP 低于下限", "CRITICAL")
    metrics = dict(chilled_dt_c=dt, cooling_kw=cooling, plant_kw=plant,
                   chiller_cop=cop, plant_cop=total_cop, plant_eer=eer,
                   plant_kw_per_rt=kw_rt, approach_c=approach, condenser_dt_c=condenser)
    return dict(id=rid, timestamp=row["timestamp"],
                **{k: fixed(n) if n is not None else None for k, n in metrics.items()})


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("rows", "mv"), ("thresholds",))
        config = data.get("thresholds", {})
        fields(config, (), DEFAULTS)
        limits = {k: number(config.get(k, default), k, True) for k, default in DEFAULTS.items()}
        rows = data["rows"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
            raise ValueError("rows 须为 1 至 10000 行")
        alerts, results = [], []
        mv = verify(data["mv"], alerts)
        previous = ""
        seen = set()
        for row in rows:
            fields(row, ("id", "timestamp"), SENSORS)
            rid = row["id"]
            if not isinstance(rid, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", rid):
                raise ValueError("采样 ID 格式无效")
            if rid in seen:
                raise ValueError("采样 ID 重复")
            seen.add(rid)
            t = timestamp(row["timestamp"])
            if t <= previous or not mv["start"] <= t < mv["end"]:
                raise ValueError("采样时间须严格递增且在报告期内")
            previous = t
            results.append(sample(row, limits, alerts))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    thresholds={k: fixed(n) for k, n in limits.items()},
                    rows=results, mv=mv, alerts=alerts)


def build_demo_data():
    normal = dict(id="A", timestamp="2025-07-01T08:00:00Z", flow_m3_h=180,
                  supply_c=7, return_c=12, chiller_kw=200, pump_kw=30, tower_kw=10,
                  tower_out_c=29, wet_bulb_c=25, condenser_out_c=34)
    return dict(rows=[normal, dict(normal, id="B", timestamp="2025-07-01T09:00:00Z",
                                   return_c=9, tower_out_c=32, condenser_out_c=40),
                      dict(normal, id="C", timestamp="2025-07-01T10:00:00Z", pump_kw=None)],
                mv=dict(option="B", start="2025-07-01T00:00:00Z", end="2025-08-01T00:00:00Z",
                        baseline_kwh=90000, report_kwh=81000, base_cdd=240, report_cdd=260,
                        kwh_per_cdd=100, base_load=500, report_load=490, kwh_per_load=50,
                        yuan_per_kwh="0.85", kg_co2_per_kwh="0.52"))


def render_markdown(report):
    m = report["mv"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"阈值（{POLICY}）",
             "、".join(f"{k}={v}" for k, v in report["thresholds"].items()),
             "", "## 同步采样（— 表示不可用）", "",
             "|编号|UTC|冷冻温差 °C|冷量 kW|全站 kW|冷机 COP|全站 COP|全站 EER (Btu/Wh)|全站 kW/RT|逼近度 °C|冷凝温差 °C|",
             "|" + "---|" * 11]
    for row in report["rows"]:
        lines.append("|" + "|".join(x if x is not None else "—" for x in row.values()) + "|")
    lines += ["", f"## IPMVP Option {m['option']} 节能核验", "",
              f"报告期 [{m['start']}, {m['end']})",
              "", f"原基线 {m['baseline_kwh']} kWh，度日调整 {m['weather_adjustment_kwh']} kWh，"
              f"负荷调整 {m['load_adjustment_kwh']} kWh，调整后 {m['adjusted_kwh']} kWh。",
              "", f"实测 {m['report_kwh']} kWh，节电 {m['savings_kwh']} kWh，"
              f"节费 {m['savings_yuan']} 元，减排 {m['reduction_kg_co2']} kg CO₂。",
              "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id'] or '报告期'} {a['code']} {a['message']}"
                 for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", token):
        raise ValueError("须使用有限定点十进制数，限12位整数、6位小数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=decimal_token, parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读、编码、嵌套深度或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
