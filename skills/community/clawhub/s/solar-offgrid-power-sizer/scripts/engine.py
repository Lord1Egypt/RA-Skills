#!/usr/bin/env python3
"""野外无电监测点离网供电核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "野外无电监测点太阳能离网功耗核算、蓄电池连阴雨续航与冬夏冗余校核器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅供辅助核算，不构成最终审计或工程验收结论。"
ZERO = D("0")
ONE = D("1")
DAY = D("24")
LIMIT = D("999999999")
PRECISION = 100
DISPLAY_UNIT = D("1e-18")
SEASONS = {"winter": "冬季", "summer": "夏季"}
SYSTEM = "voltage_v rainy_days battery_ah dod inverter_efficiency panel_w pv_efficiency recovery_margin"


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def number(obj, key, upper=LIMIT, *, allow_zero=False, integer=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        n = value
    else:
        if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?", str(value)):
            raise ValueError(f"{key} 数值格式错误")
        n = D(value)
    if integer and n.as_tuple().exponent != 0:
        raise ValueError(f"{key} 必须使用整数格式")
    if (not n.is_finite() or not -6 <= n.as_tuple().exponent <= 0
            or not ZERO <= n <= upper or (not n and not allow_zero)):
        raise ValueError(f"{key} 超出范围或精度不符")
    return n if n else ZERO


def plain(n):
    # 量化时整数位与 18 位小数都占用精度，不能沿用调用方的默认精度。
    with localcontext() as ctx:
        ctx.prec = PRECISION
        rounded = n.quantize(DISPLAY_UNIT, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def loads(devices, efficiency):
    if not isinstance(devices, list) or not 1 <= len(devices) <= 1000:
        raise ValueError("devices 需要 1 至 1000 项")
    seen = set()
    rows = []
    dc = ac = ZERO
    for row in devices:
        fields(row, "id supply quantity power_w hours_per_day")
        label = row["id"]
        if (not isinstance(label, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", label)
                or label.lower() in {"nan", "infinity", "inf"} or label.lower() in seen):
            raise ValueError("设备 id 无效或重复")
        seen.add(label.lower())
        supply = row["supply"]
        if supply not in ("DC", "AC"):
            raise ValueError("supply 仅限 DC 或 AC")
        qty = number(row, "quantity", integer=True)
        power = number(row, "power_w")
        hours = number(row, "hours_per_day", DAY)
        wh = qty * power * hours
        if supply == "DC":
            dc += wh
        else:
            ac += wh
        rows.append(dict(id=label, supply=supply, quantity=qty, power_w=power,
                         hours_per_day=hours, device_wh=wh,
                         bus_wh=wh if supply == "DC" else wh / efficiency))
    return rows, dc, ac


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = PRECISION
        ctx.rounding = ROUND_HALF_UP
        fields(data, SYSTEM + " devices winter summer")
        v = number(data, "voltage_v", integer=True)
        if v not in (D("12"), D("24"), D("48")):
            raise ValueError("voltage_v 仅限 12、24、48")
        days = number(data, "rainy_days", integer=True)
        ah = number(data, "battery_ah", allow_zero=True)
        dod = number(data, "dod", ONE)
        inv = number(data, "inverter_efficiency", ONE)
        panel = number(data, "panel_w", allow_zero=True)
        pv = number(data, "pv_efficiency", ONE)
        margin = number(data, "recovery_margin", allow_zero=True)
        system = dict(voltage_v=v, rainy_days=days, battery_ah=ah, dod=dod,
                      inverter_efficiency=inv, panel_w=panel, pv_efficiency=pv,
                      recovery_margin=margin)
        rows, dc, ac = loads(data["devices"], inv)
        # 统一保留逆变效率作分母。所有风险判定均交叉相乘，不依赖除法近似值。
        demand = dc * inv + ac
        reserve = demand * days
        target = demand * (ONE + margin)
        seasons = {}
        alerts = []
        for key, label in SEASONS.items():
            season = data[key]
            fields(season, "peak_sun_hours capacity_factor")
            sun = number(season, "peak_sun_hours", DAY)
            factor = number(season, "capacity_factor", ONE)
            usable = ah * v * dod * factor
            generation = panel * sun * pv
            minimum = reserve / (inv * dod * factor)
            seasons[key] = dict(
                peak_sun_hours=sun, capacity_factor=factor, usable_wh=usable,
                autonomy_days=usable * inv / demand, min_battery_wh=minimum,
                min_battery_ah=reserve / (inv * dod * factor * v),
                battery_surplus_wh=(usable * inv - reserve) / inv,
                pv_daily_wh=generation, min_panel_w=target / (inv * sun * pv),
                pv_surplus_wh=(generation * inv - target) / inv)
            for code, actual, required, part in (
                ("BATTERY", usable * inv, reserve, "电池连阴雨储能"),
                ("PV", generation * inv, target, "光伏日供电及回充能力"),
            ):
                if actual <= required:
                    short = actual < required
                    alerts.append(dict(level="CRITICAL" if short else "WARNING",
                                       season=key, code=code,
                                       message=label + part + ("不足，有断电风险" if short else "刚好达标，无额外冗余")))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, system=system,
                    devices=rows, daily_device_wh=dc + ac, daily_bus_wh=demand / inv,
                    reserve_wh=reserve / inv, pv_target_wh=target / inv,
                    seasons=seasons, alerts=alerts)


def display_values(value):
    if isinstance(value, D):
        return plain(value)
    if isinstance(value, dict):
        return {key: display_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [display_values(item) for item in value]
    return value


def render_markdown(r):
    r = display_values(r)
    s = r["system"]
    lines = [f"# {TITLE}", "", f"参数与判定阈值均为{POLICY}。{NOTICE}", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("冬夏两季均有余量。")
    lines += ["", "## 24 小时负载", "",
              "|设备|供电|台数|单台 W|小时/日|设备 Wh|母线 Wh|",
              "|---|---|---:|---:|---:|---:|---:|"]
    for d in r["devices"]:
        lines.append(f"|`{d['id']}`|{d['supply']}|{d['quantity']}|{d['power_w']}|"
                     f"{d['hours_per_day']}|{d['device_wh']}|{d['bus_wh']}|")
    lines += ["", f"设备日耗 {r['daily_device_wh']} Wh，逆变效率 {s['inverter_efficiency']}，"
              f"母线日耗 {r['daily_bus_wh']} Wh。", "", "## 冬夏冗余", "",
              f"电池组 {s['voltage_v']} V / {s['battery_ah']} Ah，放电深度上限 {s['dod']}，"
              f"连阴雨 {s['rainy_days']} 天需可用电量 {r['reserve_wh']} Wh。",
              "", f"光伏 {s['panel_w']} W，综合效率 {s['pv_efficiency']}，回充裕量比例 "
              f"{s['recovery_margin']}，日目标 {r['pv_target_wh']} Wh。", "",
              "|指标|冬季|夏季|", "|---|---:|---:|"]
    for key, name in (
        ("peak_sun_hours", "最差月峰值日照 h/日"), ("capacity_factor", "容量保留系数"),
        ("usable_wh", "可用电量 Wh"), ("autonomy_days", "续航天数"),
        ("min_battery_wh", "最低标称 Wh"), ("min_battery_ah", "最低标称 Ah"),
        ("battery_surplus_wh", "储能余量 Wh"), ("pv_daily_wh", "光伏日产 Wh"),
        ("min_panel_w", "最低光伏 W"), ("pv_surplus_wh", "日发电余量 Wh"),
    ):
        lines.append(f"|{name}|{r['seasons']['winter'][key]}|{r['seasons']['summer'][key]}|")
    return "\n".join(lines + ["", "负余量表示缺口。判定使用未舍入值，选型需向上留量。"])


def demo():
    return dict(voltage_v=24, rainy_days=3, battery_ah=100, dod="0.8",
                inverter_efficiency="0.9", panel_w=300, pv_efficiency="0.8",
                recovery_margin="0.25",
                winter=dict(peak_sun_hours=2, capacity_factor="0.6"),
                summer=dict(peak_sun_hours=5, capacity_factor=1),
                devices=[dict(id="sensor", supply="DC", quantity=2, power_w=5, hours_per_day=24),
                         dict(id="modem", supply="DC", quantity=1, power_w=10, hours_per_day=6),
                         dict(id="camera", supply="AC", quantity=1, power_w=36, hours_per_day=6)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(token):
    raise ValueError("JSON 不允许非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=str, parse_float=str,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
        if args.format == "json":
            print(json.dumps(display_values(report), ensure_ascii=False, indent=2))
        else:
            print(render_markdown(report))
    except DecimalException:
        print("[ERROR] 十进制计算或数值格式化失败", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, RecursionError):
        print("[ERROR] 无法读取或解析输入，请检查文件、编码和嵌套深度", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
