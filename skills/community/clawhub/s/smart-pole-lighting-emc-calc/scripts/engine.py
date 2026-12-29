#!/usr/bin/env python3
"""智慧灯杆配电与照明节能分成测算。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "市政路灯/智慧灯杆配电负载、多时段调光节能率与合同能源管理（EMC）效益分成核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，非最终审计、设计或结算依据。节能仅计照明，须以现场计量复核。"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
RHO = D("0.0175")
AUX = "cell_5g_w camera_w sensor_w screen_w charger_w"
PHASES = ("A", "B", "C")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    value = obj[key]
    require(isinstance(value, list) and value, f"{key} 须为非空数组")
    return value


def number(obj, key, high="999999999", positive=False, places=6):
    value = obj[key]
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(r"-?[0-9]{1,9}(?:[.][0-9]{1,6})?", str(value)),
            f"{key} 须为普通十进制数，整数部分最多9位，小数最多6位")
    n = D(value)
    require(ZERO <= n <= D(high) and (not positive or n > ZERO)
            and n.as_tuple().exponent >= -places, f"{key} 超出范围或精度")
    return n or ZERO


def integer(obj, key, limit):
    v = obj[key]
    require(type(v) is int and ONE <= D(v) <= D(limit), f"{key} 须为1至{limit}的整数")
    return v


def identifier(obj, seen):
    key = obj["id"]
    require(isinstance(key, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", key)
            and key not in seen, "id 格式错误或重复")
    seen.add(key)
    return key


def fixed(n, unit="0.000001"):
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def cash(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP) or D("0.00")


def electrical(data, limit, alert):
    circuits, seen = [], set()
    old = led = ZERO
    for c in rows(data, "circuits"):
        fields(c, "id voltage_v pf area_mm2 poles")
        cid = identifier(c, seen)
        voltage = number(c, "voltage_v", positive=True)
        pf = number(c, "pf", "1", True)
        area = number(c, "area_mm2", positive=True)
        divisor = voltage * pf
        watts = dict.fromkeys(PHASES, ZERO)
        moments = watts.copy()
        poles = []
        for p in rows(c, "poles"):
            fields(p, "id phase distance_m baseline_w led_w", AUX)
            pid = identifier(p, seen)
            phase = p["phase"]
            require(phase in PHASES, "phase 须为 A/B/C")
            distance = number(p, "distance_m", positive=True)
            old += number(p, "baseline_w", positive=True)
            light = number(p, "led_w", positive=True)
            led += light
            load = light + sum((number(p, k) for k in AUX.split() if k in p), ZERO)
            watts[phase] += load
            moments[phase] += load * distance
            poles.append(dict(id=pid, phase=phase, total_w=fixed(load), current_a=fixed(load/divisor)))
        total = sum(watts.values(), ZERO)
        imbalance = max(abs(D(3)*v-total) for v in watts.values()) * HUNDRED / total
        phases = {}
        for phase in PHASES:
            # Compare products before division and report rounding.
            numerator = D(2)*RHO*moments[phase]*HUNDRED
            denominator = area*divisor*voltage
            over = numerator > limit*denominator
            phases[phase] = dict(total_w=fixed(watts[phase]), current_a=fixed(watts[phase]/divisor),
                                 drop_pct=fixed(numerator/denominator), over_limit=over)
            if over:
                alert("CRITICAL", "VOLTAGE_DROP", f"{cid} 回路 {phase} 相压降超过拟议限值")
        circuits.append(dict(id=cid, poles=poles, phases=phases, total_w=fixed(total),
                             max_current_a=fixed(max(watts.values())/divisor),
                             imbalance_pct=fixed(imbalance)))
    return circuits, old, led


def energy(data, old, led):
    days_total = hours = equivalent = ZERO
    details = []
    for s in rows(data, "seasons"):
        fields(s, "days hours stages")
        days = D(integer(s, "days", 366))
        days_total += days
        burn = number(s, "hours", "24", True)
        previous = weighted = ZERO
        for stage in rows(s, "stages"):
            fields(stage, "end_h power_pct")
            end = number(stage, "end_h", "24", True)
            require(previous < end <= burn, "调光结束时刻须递增且不超过燃灯时长")
            weighted += (end-previous)*number(stage, "power_pct", "100")/HUNDRED
            previous = end
        require(previous == burn, "调光时段未覆盖全部燃灯时间")
        hours += days*burn
        equivalent += days*weighted
        details.append(dict(days=int(days), burn_h=fixed(days*burn), equivalent_h=fixed(days*weighted)))
    require(days_total in (D(365), D(366)), "全年须为365或366天")
    before = old*hours/D(1000)
    after = led*equivalent/D(1000)
    saved = before-after
    benefit = cash(saved*number(data, "tariff"))
    return dict(seasons=details, baseline_kwh=fixed(before), led_kwh=fixed(after),
                saved_kwh=fixed(saved), savings_pct=fixed(saved*HUNDRED/before),
                savings_yuan=fixed(benefit, "0.01"),
                co2_kg=fixed(saved*number(data, "co2_factor"))), benefit, saved


def irr(investment, flows):
    """在六位百分数的舍入分界上二分，避免对近似根二次舍入。"""
    total = sum(flows, ZERO)
    if not total:
        return None
    if total == investment:
        return fixed(ZERO)
    # 搜索 (1 + IRR) 的整数刻度，每格为 0.000001 个百分点。
    # 因子 ≥ 1 时，现值不超过总回款除以因子。
    scale = D("100000000")
    low, high = ZERO, (ONE + total // investment) * scale
    with localcontext() as ctx:
        # 半格因子至多有 high 的位数再加一位，每年为精确乘加预留这些位。
        ctx.prec += len(flows) * (high.adjusted() + 2)
        while low < high:
            mid = (low + high) // D(2)
            factor = (mid + D("0.5")) / scale
            # 净现值乘以正因子 factor**年数，符号不变且无需逐年除法。
            balance = -investment
            for amount in flows:
                balance = balance * factor + amount
            if balance > ZERO or (balance == ZERO and factor > ONE):
                low = mid + ONE
            else:
                high = mid
        return fixed((low - scale) * HUNDRED / scale)


def settlement(data, benefit, alert):
    investment = cash(number(data, "investment", positive=True, places=2))
    schedule = []
    start = 1
    conflict = False
    for band in rows(data, "sharing"):
        fields(band, "from_year to_year esco_pct municipal_pct")
        first = integer(band, "from_year", 100)
        last = integer(band, "to_year", 100)
        require(first == start and first <= last, "分成须从第1年起连续且有序")
        pct = number(band, "esco_pct", "100")
        if pct + number(band, "municipal_pct", "100") != HUNDRED:
            conflict = True
            alert("CRITICAL", "SHARE_CONFLICT", f"第{first}至{last}年分成合计不等于100%")
        schedule.extend((year, pct) for year in range(first, last+1))
        start = last+1
    result = dict(investment_yuan=fixed(investment, "0.01"), years=[], irr_pct=None, payback_years=None)
    if conflict:
        return result
    balance = -investment
    flows = []
    for year, pct in schedule:
        income = cash(max(benefit, ZERO)*pct/HUNDRED)
        flows.append(income)
        if balance < ZERO <= balance+income:
            result["payback_years"] = fixed(D(year)-ONE-balance/income)
        balance += income
        result["years"].append(dict(year=year, esco_pct=fixed(pct), municipal_pct=fixed(HUNDRED-pct),
                                    esco_yuan=fixed(income, "0.01"),
                                    municipal_yuan=fixed(max(benefit, ZERO)-income, "0.01"),
                                    esco_balance_yuan=fixed(balance, "0.01")))
    result["irr_pct"] = irr(investment, flows)
    if balance < ZERO:
        alert("WARNING", "NO_PAYBACK", "合同期内未收回投资")
    return result


def calculate(data):
    with localcontext(Context(prec=96, rounding=ROUND_HALF_UP)):
        fields(data, "circuits seasons tariff co2_factor investment sharing", "drop_limit_pct")
        limit = number(data, "drop_limit_pct", "100", True) if "drop_limit_pct" in data else D(5)
        alerts = []

        def alert(level, code, message):
            alerts.append(dict(level=level, code=code, message=message))

        circuits, old, led = electrical(data, limit, alert)
        annual, benefit, saved = energy(data, old, led)
        if saved <= ZERO:
            alert("WARNING", "NO_SAVINGS", "照明无正节能量，分成基数为零")
        return dict(policy=POLICY, disclaimer=NOTICE, drop_limit_pct=fixed(limit),
                    circuits=circuits, annual=annual, emc=settlement(data, benefit, alert), alerts=alerts)


def build_demo_data():
    def feeder(name, area):
        return dict(id=name, voltage_v=220, pf="0.95", area_mm2=area,
                    poles=[dict(id=name+phase, phase=phase, distance_m=distance,
                                baseline_w=400, led_w=150, camera_w=15, sensor_w=5,
                                cell_5g_w=60, screen_w=70, charger_w=3500 if phase == "A" else 0)
                           for phase, distance in zip(PHASES, (300, 200, 100))])

    def season(days, hours):
        return dict(days=days, hours=hours, stages=[dict(end_h=5, power_pct=100),
                    dict(end_h=9, power_pct=40), dict(end_h=hours, power_pct=75)])

    return dict(circuits=[feeder("F", 25), feeder("G", 10)],
                seasons=[season(180, 10), season(185, 14)], tariff="0.8", co2_factor="0.55",
                investment=45000, sharing=[dict(from_year=1, to_year=3, esco_pct=80, municipal_pct=20),
                                          dict(from_year=4, to_year=6, esco_pct=60, municipal_pct=40)])


def render_markdown(report):
    a, e = report["annual"], report["emc"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"项目参数及压降限值 {report['drop_limit_pct']}% 均为{POLICY}。", "", "## 风险提示", ""]
    lines.extend(f"- **{x['level']}** {x['code']} {x['message']}" for x in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 满载配电（铜线相零回路估算）"]
    for c in report["circuits"]:
        lines += ["", f"### {c['id']} · {c['total_w']} W，最大相电流 {c['max_current_a']} A，"
                  f"三相不平衡率 {c['imbalance_pct']}%", "",
                  "|杆号|相|功率 W|电流 A|", "|---|---|---:|---:|"]
        lines.extend(f"|{p['id']}|{p['phase']}|{p['total_w']}|{p['current_a']}|" for p in c["poles"])
        lines += ["", "|相|功率 W|电流 A|末端压降 %|超限|", "|---|---:|---:|---:|---|"]
        for phase, p in c["phases"].items():
            lines.append(f"|{phase}|{p['total_w']}|{p['current_a']}|{p['drop_pct']}|"
                         f"{'是' if p['over_limit'] else '否'}|")
    lines += ["", "## 年度照明节能", "", "|天数|燃灯小时|等效满功率小时|", "|---:|---:|---:|"]
    lines.extend(f"|{s['days']}|{s['burn_h']}|{s['equivalent_h']}|" for s in a["seasons"])
    lines += ["", f"基准 {a['baseline_kwh']} kWh，改造后 {a['led_kwh']} kWh，"
              f"节电 {a['saved_kwh']} kWh（{a['savings_pct']}%），"
              f"节费 {a['savings_yuan']} 元，减排 CO₂ {a['co2_kg']} kg。", "",
              "## EMC 年度分成（元）", "", f"期初投资 {e['investment_yuan']} 元。"]
    if not e["years"]:
        return "\n".join(lines + ["", "分成冲突，暂停结算。"])
    rate = e["irr_pct"]+"%" if e["irr_pct"] else "无正回款，无法计算"
    period = e["payback_years"]+" 年" if e["payback_years"] else "合同期内未回收"
    lines += ["", f"ESCO 年 IRR {rate}，静态回收期 {period}。", "",
              "|年|ESCO %|市政 %|ESCO 收益|市政收益|ESCO 累计净额|", "|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|"+"|".join(map(str, row.values()))+"|" for row in e["years"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def decimal_token(token):
    require(re.fullmatch(r"-?[0-9]{1,9}[.][0-9]{1,6}", token), "小数格式错误")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(x["level"] == "CRITICAL" for x in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
