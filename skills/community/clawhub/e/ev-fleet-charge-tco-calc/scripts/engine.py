#!/usr/bin/env python3
"""车队分时充电与全生命周期成本核算。"""
import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "新能源车队/园区充电桩错峰调度负荷核算与电车/油车全生命周期 TCO 对比器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计、供电安全或投资结论。"
ZERO = D(0)
SITE = "charger_kw transformer_kw efficiency target_ratio"
ECON = ("annual_km ev_kwh_100km winter_loss ice_l_100km fuel_price grid_factor "
        "fuel_factor battery_reserve charger_capex")
COST = "purchase subsidy residual maintenance insurance"


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须完整且仅含 {names}")


def number(raw):
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(raw, str) and not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,6})?", raw):
        raise ValueError("十进制格式无效")
    n = D(raw)
    if not n.is_finite() or not ZERO <= n <= D("1000000000") or n.as_tuple().exponent < -6:
        raise ValueError("数值越界或超过六位小数")
    return n if n else ZERO


def numbers(obj, names):
    return {key: number(obj[key]) for key in names.split()}


def integer(raw, low, high):
    if type(raw) is not int or not low <= raw <= high:
        raise ValueError(f"需要 {low} 至 {high} 的整数")
    return raw


def rows(raw, limit):
    if not isinstance(raw, list) or not 1 <= len(raw) <= limit:
        raise ValueError(f"需要 1 至 {limit} 条记录")
    return raw


def fmt(value, unit="0.000001"):
    rounded = value.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0"


def money(value):
    return fmt(value, "0.01")


def parse(data):
    fields(data, "step chargers windows vehicles years charger_life ev ice " + SITE + " " + ECON)
    p = numbers(data, SITE + " " + ECON)
    step = integer(data["step"], 15, 60)
    if step not in (15, 60):
        raise ValueError("步长限 15 或 60")
    for key, limit in (("chargers", 1000), ("years", 100), ("charger_life", 100)):
        p[key] = D(integer(data[key], 1, limit))
    if (not all(p[k] for k in (SITE + " annual_km ev_kwh_100km ice_l_100km").split())
            or p["efficiency"] > 1 or p["winter_loss"] >= 1):
        raise ValueError("功率、比例、里程和单耗须为正，效率至多 1，折损小于 1")
    for kind in ("ev", "ice"):
        fields(data[kind], COST)
        c = p[kind] = numbers(data[kind], COST)
        if not c["purchase"] or c["subsidy"] + c["residual"] > c["purchase"]:
            raise ValueError("购置价须为正且不低于补贴与残值之和")

    def minute(value):
        t = integer(value, 0, 2880)
        if t % step:
            raise ValueError("时间须对齐步长")
        return t

    slots = []
    for w in rows(data["windows"], 96):
        fields(w, "start end band price base_kw")
        a, b = minute(w["start"]), minute(w["end"])
        if a >= b or (slots and a != slots[-1]["end"]) or w["band"] not in ("valley", "flat", "peak"):
            raise ValueError("时窗须连续递增且电价类型有效")
        values = numbers(w, "price base_kw")
        for t in range(a, b, step):
            slots.append(dict(start=t, end=t + step, band=w["band"], **values))
    if slots[-1]["end"] - slots[0]["start"] > 1440:
        raise ValueError("调度跨度不得超过一天")
    cars = {}
    for v in rows(data["vehicles"], 64):
        fields(v, "id arrival departure battery_kwh soc target_soc")
        key = v["id"]
        if not isinstance(key, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", key) or key in cars:
            raise ValueError("车辆编号无效或重复")
        a, b = minute(v["arrival"]), minute(v["departure"])
        if not slots[0]["start"] <= a < b <= slots[-1]["end"]:
            raise ValueError("车辆到离时间越界或逆序")
        cap, soc, target = numbers(v, "battery_kwh soc target_soc").values()
        if not cap or not soc <= target <= 1:
            raise ValueError("电池容量或荷电状态无效")
        cars[key] = dict(arrival=a, departure=b, cap=cap, soc=soc, need=cap * (target - soc))
    return p, slots, cars, D(step) / 60


def dispatch(cars, slots, limit, count):
    # 电池侧流量。交替路径上的中间时段总量不变，增量成本只取决于终点电价。
    used = [ZERO] * len(slots)
    flows = {k: [ZERO] * len(slots) for k in cars}
    order = sorted(range(len(slots)), key=lambda j: (slots[j]["price"], j))
    eligible = {k: [j for j in order if v["arrival"] <= slots[j]["start"] < v["departure"]]
                for k, v in cars.items()}
    for root in sorted(cars, key=lambda k: (cars[k]["departure"], k)):
        left = cars[root]["need"]
        while left:
            free = next((j for j in order if used[j] < count * limit), None)
            if free is None:
                break
            if free in eligible[root] and flows[root][free] < limit:
                delta = min(left, count * limit - used[free], limit - flows[root][free])
                flows[root][free] += delta
                used[free] += delta
                left -= delta
                continue
            queue = deque([root])
            previous = {root: None}
            parents = {}
            while queue:
                k = queue.popleft()
                for j in eligible[k]:
                    if j in parents or flows[k][j] >= limit:
                        continue
                    parents[j] = k
                    for other, flow in flows.items():
                        if flow[j] and other not in previous:
                            previous[other] = j
                            queue.append(other)
            end = next((j for j in order if j in parents and used[j] < count * limit), None)
            if end is None:
                break
            delta = min(left, count * limit - used[end])
            path = []
            j = end
            while j is not None:
                k = parents[j]
                back = previous[k]
                path.append((k, j, back))
                delta = min(delta, limit - flows[k][j])
                if back is not None:
                    delta = min(delta, flows[k][back])
                j = back
            for k, j, back in path:
                flows[k][j] += delta
                if back is not None:
                    flows[k][back] -= delta
            used[end] += delta
            left -= delta
    return used, flows


def economics(p, n, price_sum, energy):
    years = p["years"]
    km = n * p["annual_km"]
    fuel = km * p["ice_l_100km"] / 100
    # 统一分母，差额与回收边界在除法前判断。
    demand = km * p["ev_kwh_100km"] / 100
    divisor = p["efficiency"] * (1 - p["winter_loss"])
    scale = divisor * energy
    upfront = p["chargers"] * p["charger_capex"]
    amort = upfront * min(years, p["charger_life"])
    result = dict(avg_price=fmt(price_sum / energy), annual_grid_kwh=fmt(demand / divisor),
                  annual_fuel_l=fmt(fuel),
                  annual_co2_saved_kg=fmt((fuel * p["fuel_factor"] * divisor
                                           - demand * p["grid_factor"]) / divisor))
    annual, capital, totals = {}, {}, {}
    for kind in ("ev", "ice"):
        c = p[kind]
        ev = kind == "ev"
        capital[kind] = n * (c["purchase"] - c["subsidy"])
        reserve = n * p["battery_reserve"] if ev else ZERO
        spend = demand * price_sum if ev else fuel * p["fuel_price"] * scale
        annual[kind] = spend + (n * (c["maintenance"] + c["insurance"]) + reserve) * scale
        charge = amort if ev else ZERO
        totals[kind] = (((capital[kind] - n * c["residual"]) * scale + annual[kind] * years)
                        * p["charger_life"] + charge * scale)
        denom = scale * p["charger_life"]
        result[kind] = dict(purchase=money(n * c["purchase"]), subsidy=money(n * c["subsidy"]),
                            residual=money(n * c["residual"]), energy=money(spend * years / scale),
                            maintenance=money(n * c["maintenance"] * years),
                            insurance=money(n * c["insurance"] * years),
                            reserve=money(reserve * years), charger=money(charge / p["charger_life"]),
                            total=money(totals[kind] / denom),
                            per_km=fmt(totals[kind] / (denom * km * years)))
    gap = capital["ev"] + upfront - capital["ice"]
    saving = annual["ice"] - annual["ev"]
    def payback(multiplier):
        if gap <= 0:
            return "0"
        return fmt(gap * scale * multiplier / saving) if saving > 0 else None

    result.update(tco_saved=money((totals["ice"] - totals["ev"]) / denom),
                  upfront_gap=money(gap), annual_saved=money(saving / scale),
                  payback_years=payback(D(1)), payback_km=payback(km))
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        p, slots, cars, hours = parse(data)
        cars = dict(sorted(cars.items()))
        eff = p["efficiency"]
        used, flows = dispatch(cars, slots, hours * p["charger_kw"] * eff, p["chargers"])
        alerts, schedule, vehicles = [], [], []

        def alert(level, code, message):
            alerts.append(dict(level=level, code=code, message=message))

        n = D(len(cars))
        target = p["target_ratio"] * n
        required = int(target) + int(target % 1 != 0)
        gap = max(0, required - int(p["chargers"]))
        if gap:
            alert("WARNING", "RATIO_GAP", f"按拟议桩车比缺 {gap} 桩")
        price_sum = peak = ZERO
        for j, s in enumerate(slots):
            load = s["base_kw"] * hours * eff + used[j]
            peak = max(peak, load)
            price_sum += used[j] * s["price"]
            if load > p["transformer_kw"] * hours * eff:
                alert("CRITICAL", "OVERLOAD", f"第 {s['start']} 分钟起负荷超限，有需量费用或跳闸风险")
            schedule.append(dict(start=s["start"], end=s["end"], band=s["band"],
                                 price=fmt(s["price"]), base_kw=fmt(s["base_kw"]),
                                 grid_kwh=fmt(used[j] / eff), load_kw=fmt(load / (hours * eff)),
                                 battery_kwh={k: fmt(f[j]) for k, f in flows.items() if f[j]}))
        for k, car in cars.items():
            delivered = sum(flows[k], ZERO)
            missing = car["need"] - delivered
            if missing:
                alert("CRITICAL", "SHORTFALL", f"{k} 离站前未达到目标电量")
            vehicles.append(dict(id=k, departure=car["departure"], need_kwh=fmt(car["need"]),
                                 delivered_kwh=fmt(delivered), missing_kwh=fmt(missing),
                                 final_soc=fmt(car["soc"] + delivered / car["cap"])))
        energy = sum(used, ZERO)
        if not energy:
            alert("WARNING", "NO_SAMPLE", "无充电样本，无法推算年度成本")
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                    grid_factor=fmt(p["grid_factor"]), fuel_factor=fmt(p["fuel_factor"]),
                    transformer_kw=fmt(p["transformer_kw"]), peak_kw=fmt(peak / (hours * eff)),
                    ratio=fmt(p["chargers"] / n), target_ratio=fmt(p["target_ratio"]),
                    charger_gap=gap, grid_kwh=fmt(energy / eff), cost=money(price_sum / eff),
                    schedule=schedule, vehicles=vehicles,
                    tco=economics(p, n, price_sum, energy) if energy else None)


def build_demo_data():
    return dict(step=60, chargers=1, charger_kw=40, transformer_kw=70,
                efficiency="0.9", target_ratio=1,
                windows=[dict(start=1320, end=1380, band="peak", price="1.2", base_kw=20),
                         dict(start=1380, end=1440, band="flat", price="0.8", base_kw=30),
                         dict(start=1440, end=1560, band="valley", price="0.4", base_kw=35)],
                vehicles=[dict(id="A", arrival=1320, departure=1440, battery_kwh=60,
                               soc="0.2", target_soc="0.8"),
                          dict(id="B", arrival=1380, departure=1560, battery_kwh=80,
                               soc="0.1", target_soc="0.9")],
                years=5, charger_life=10, annual_km=40000, ev_kwh_100km=18,
                winter_loss="0.2", ice_l_100km=9, fuel_price=8, grid_factor="0.5",
                fuel_factor="2.3", battery_reserve=2000, charger_capex=20000,
                ev=dict(purchase=160000, subsidy=5000, residual=40000,
                        maintenance=1500, insurance=5000),
                ice=dict(purchase=120000, subsidy=0, residual=30000,
                         maintenance=3500, insurance=4000))


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"参数及排放因子均为{POLICY}。电网 {r['grid_factor']} kg/kWh，燃油 {r['fuel_factor']} kg/L。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 错峰调度", "",
              f"峰值 {r['peak_kw']} kW，容量 {r['transformer_kw']} kW，购电 {r['grid_kwh']} kWh，"
              f"费用 {r['cost']} 元。桩车比 {r['ratio']}，目标 {r['target_ratio']}，缺 {r['charger_gap']} 桩。",
              "", "|分钟区间|时段|元/kWh|基础 kW|购电 kWh|总 kW|车辆入电 kWh|", "|---|---|---:|---:|---:|---:|---|"]
    for s in r["schedule"]:
        allocation = "、".join(f"{k} {v}" for k, v in s["battery_kwh"].items())
        lines.append(f"|{s['start']}–{s['end']}|{s['band']}|{s['price']}|{s['base_kw']}|"
                     f"{s['grid_kwh']}|{s['load_kw']}|{allocation}|")
    lines += ["", "|车辆|离站分钟|需求 kWh|入电 kWh|缺口 kWh|离站 SoC|", "|---|---:|---:|---:|---:|---:|"]
    for v in r["vehicles"]:
        lines.append("|" + "|".join(map(str, v.values())) + "|")
    lines += ["", "## 全生命周期 TCO", ""]
    t = r["tco"]
    if t:
        lines += [f"按已排电量均价 {t['avg_price']} 元/kWh 外推。年购电 {t['annual_grid_kwh']} kWh，"
                  f"年用油 {t['annual_fuel_l']} L，年减排 {t['annual_co2_saved_kg']} kg CO₂。", "",
                  "|项目（元）|电车|油车|", "|---|---:|---:|"]
        labels = "购置 补贴（减） 残值（减） 能源 保养 保险 电池储备 桩摊销 合计 元/公里"
        for key, label in zip(t["ev"], labels.split()):
            lines.append(f"|{label}|{t['ev'][key]}|{t['ice'][key]}|")
        period = ("无法回本" if t["payback_years"] is None else
                  f"{t['payback_years']} 年，车队累计 {t['payback_km']} 公里")
        lines += ["", f"电车总节省 {t['tco_saved']} 元，初始多投入 {t['upfront_gap']} 元，"
                  f"年运营节省 {t['annual_saved']} 元。静态回收期为{period}。"]
    else:
        lines.append("无充电样本，暂停外推。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_token(token):
    raise ValueError("禁止非有限数或指数记法")


def decimal_token(token):
    if "e" in token.lower():
        return invalid_token(token)
    return number(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == Path("-")
                   else args.input.read_text(encoding="utf-8-sig"))
            data = json.loads(raw, parse_float=decimal_token, parse_constant=invalid_token,
                              object_pairs_hook=unique_object)
        r = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(r) if args.format == "md" else json.dumps(r, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
