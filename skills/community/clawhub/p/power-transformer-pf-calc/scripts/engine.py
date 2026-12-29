#!/usr/bin/env python3
"""配电变压器月度辅助核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工业与园区配电变压器负载率、三相不平衡及无功功率因数（cosφ）力调电费奖惩核算器"
NOTICE = "仅供辅助估算，非最终审计、结算或电气设计签章依据。补偿量假设负荷恒定，需现场复核。"
TAG = "拟议 / PENDING_POLICY_PARAM"
ZERO, ONE, H = D("0"), D("1"), D("100")
DEFAULTS = dict(low_pct="25", zone_min_pct="40", zone_max_pct="80",
                high_pct="85", overload_pct="100", warn_pct="15",
                critical_pct="25", target_pf="0.90", penalty_pct="0.5", bonus_pct="0.1")
MEASURES = ("rated_kva peak_kw peak_kvar hours active_kwh reactive_kvarh "
            "iron_kw rated_copper_kw base_yuan")


def fields(obj, required, optional=""):
    if not isinstance(obj, dict) or not set(required.split()) <= obj.keys() <= set(
            required.split() + optional.split()):
        raise ValueError(f"字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    places = 2 if key == "base_yuan" else 6
    if not n.is_finite() or not ZERO <= n <= D("1000000000000") or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超范围或精度超限")
    return n if n else ZERO


def fmt(n, unit="0.000001"):
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded or abs(rounded), "f")


def policy(raw):
    fields(raw, "", " ".join(DEFAULTS))
    p = {k: number(raw.get(k, v), k) for k, v in DEFAULTS.items()}
    if not (ZERO < p["low_pct"] <= p["zone_min_pct"] < p["zone_max_pct"]
            <= p["high_pct"] < p["overload_pct"] == H):
        raise ValueError("负载阈值顺序错误，额定上限固定为 100%")
    if not ZERO <= p["warn_pct"] < p["critical_pct"] <= H:
        raise ValueError("三相阈值顺序错误")
    if not ZERO < p["target_pf"] <= ONE or max(p["penalty_pct"], p["bonus_pct"]) > ONE:
        raise ValueError("目标功率因数或费率越界")
    return p


def phases(values, p, alert):
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError("currents_a 必须有三相")
    amps = [number(v, "currents_a") for v in values]
    top, total = max(amps), sum(amps, ZERO)
    if not top:
        raise ValueError("三相全零，无法计算不平衡率")
    span = (top - min(amps)) * H
    if span > p["critical_pct"] * top:
        alert("CRITICAL", "UNBALANCE", "三相极差率超过严重阈值")
    elif span > p["warn_pct"] * top:
        alert("WARN", "UNBALANCE", "三相极差率超过预警阈值")
    deviation = max(abs(D("3") * i - total) for i in amps)
    return dict(unbalance_pct=fmt(span / top), mean_deviation_pct=fmt(deviation * H / total))


def billing(a, q, hours, base, p, alert):
    target = p["target_pf"]
    energy_sq = a * a + q * q
    pf = a / energy_sq.sqrt()
    delta = target * target * energy_sq - a * a
    bank = rate = ZERO
    if delta > ZERO:
        alert("WARN", "LOW_PF", "月功率因数低于目标")
        rate = (target - pf) * H * p["penalty_pct"]
        bank = (q - a * (ONE - target * target).sqrt() / target) / hours
    elif delta < ZERO:
        rate = (target - pf) * H * p["bonus_pct"]
    amount = D(fmt(base * rate / H, "0.01"))
    # 最小容量按百万分之一 kvar 向上取足，避免显示值欠补。
    capacity = D(fmt(bank))
    if capacity < bank:
        capacity += D("0.000001")
    return dict(pf=fmt(pf), adjustment_pct=fmt(rate), adjustment_yuan=fmt(amount, "0.01"),
                adjusted_yuan=fmt(base + amount, "0.01"), capacitor_kvar=fmt(capacity))


def audit(row, p, seen, alerts):
    fields(row, "id currents_a " + MEASURES)
    ident = row["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", ident):
        raise ValueError("变压器编号格式错误")
    if ident in seen:
        raise ValueError("变压器编号重复")
    seen.add(ident)

    def alert(level, code, message):
        alerts.append(dict(id=ident, level=level, code=code, message=message))

    rated, kw, kvar, hours, a, q, iron, copper, base = (
        number(row[k], k) for k in MEASURES.split())
    if not rated or not a or not ZERO < hours <= D("744"):
        raise ValueError("额定容量和有功电量必须为正，运行时间须在 (0,744] 小时")
    peak_sq = kw * kw + kvar * kvar
    energy_sq = a * a + q * q
    if energy_sq > peak_sq * hours * hours:
        raise ValueError("平均视在功率超过峰值")
    # 比较平方量，避免开方、除法或显示舍入影响阈值判定。
    def zone(square, scale, name, label):
        scaled = square * H * H

        def limit(key):
            return (scale * p[key]) ** 2

        if scaled > limit("overload_pct"):
            alert("CRITICAL", name + "_OVERLOAD", label + "超过额定容量")
        elif scaled > limit("high_pct"):
            alert("CRITICAL", name + "_HIGH", label + "超过高负载阈值")
        if name == "AVG" and scaled < limit("low_pct"):
            alert("WARN", "UNDERLOAD", "月均负载偏低，需核实是否长期轻载")
        return limit("zone_min_pct") <= scaled <= limit("zone_max_pct")

    peak_zone = zone(peak_sq, rated, "PEAK", "峰值")
    avg_zone = zone(energy_sq, rated * hours, "AVG", "月均")
    peak, avg = peak_sq.sqrt(), energy_sq.sqrt() / hours
    iron_loss = iron * hours
    copper_loss = copper * energy_sq / (rated * rated * hours)
    result = dict(id=ident, peak_kva=fmt(peak), avg_kva=fmt(avg),
                  peak_pct=fmt(peak * H / rated), avg_pct=fmt(avg * H / rated),
                  peak_in_zone=peak_zone, avg_in_zone=avg_zone,
                  iron_kwh=fmt(iron_loss), copper_kwh=fmt(copper_loss),
                  loss_kwh=fmt(iron_loss + copper_loss))
    result.update(phases(row["currents_a"], p, alert))
    result.update(billing(a, q, hours, base, p, alert))
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, "transformers", "policy")
        p = policy(data.get("policy", {}))
        rows = data["transformers"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
            raise ValueError("需要 1 至 1000 台变压器")
        seen, alerts = set(), []
        results = [audit(row, p, seen, alerts) for row in rows]
        return dict(policy_status=TAG, disclaimer=NOTICE,
                    policy={k: format(v, "f") for k, v in p.items()},
                    transformers=results, alerts=alerts)


def demo():
    common = dict(rated_kva=1000, hours=600, iron_kw="1.2", rated_copper_kw=10,
                  base_yuan=200000, currents_a=[800, 810, 820])
    normal = dict(common, id="T-A", peak_kw=720, peak_kvar=210,
                  active_kwh=288000, reactive_kvarh=84000)
    light = dict(common, id="T-B", peak_kw=360, peak_kvar=270,
                 active_kwh=96000, reactive_kvarh=72000, currents_a=[200, 180, 160],
                 base_yuan=60000)
    heavy = dict(common, id="T-C", peak_kw=960, peak_kvar=720,
                 active_kwh=432000, reactive_kvarh=324000, currents_a=[1900, 1700, 1300],
                 base_yuan=300000)
    return dict(transformers=[normal, light, heavy])


def markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 参数（{TAG}）", "",
             f"轻载 <{p['low_pct']}%，经济区间 {p['zone_min_pct']}% 至 {p['zone_max_pct']}%，"
             f"高负载 >{p['high_pct']}%，过载 >{p['overload_pct']}%。",
             f"三相预警 >{p['warn_pct']}%，严重 >{p['critical_pct']}%。"
             f"目标 cosφ {p['target_pf']}，每差 0.01 加收 {p['penalty_pct']}% 或减收 {p['bonus_pct']}%。",
             "", "## 风险提示", ""]
    lines.extend("- **{level}** {id} {code}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    for t in r["transformers"]:
        lines.extend(["", "## " + t["id"], "", "|工况|视在功率 kVA|负载率 %|经济区间内|",
                      "|---|---:|---:|---|"])
        for k, label in (("peak", "峰值"), ("avg", "月均")):
            inside = "是" if t[k + "_in_zone"] else "否"
            lines.append(f"|{label}|{t[k+'_kva']}|{t[k+'_pct']}|{inside}|")
        lines.extend(["", "估计铁损 {iron_kwh}、铜损 {copper_kwh}，合计 {loss_kwh} kWh。".format(**t),
                      "", "三相极差率 {unbalance_pct}%，最大均值偏差率 {mean_deviation_pct}%。".format(**t),
                      "", "月 cosφ {pf}，力调 {adjustment_pct}%（正罚负奖），调整 {adjustment_yuan} 元，"
                      "调整后 {adjusted_yuan} 元。最低补偿 {capacitor_kvar} kvar。".format(**t)])
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


def parse(text):
    return json.loads(text, parse_float=D, parse_int=D, parse_constant=reject_constant,
                      object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="月度 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        detail = str(exc) if type(exc) is ValueError else "请检查文件、编码和 JSON 数值或结构"
        print("[ERROR] 输入无效，" + detail, file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
