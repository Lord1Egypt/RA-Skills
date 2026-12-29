#!/usr/bin/env python3
"""污水厂单厂逐日工艺台账复核。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "市政/工业污水处理厂 BOD/COD/总氮总磷去除率、出水达标与药剂投加吨水成本审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作环境工程辅助复核，非最终审计或法定达标结论。请按项目许可和工况核实全部阈值。"
POLL = ("COD", "BOD5", "SS", "NH3-N", "TN", "TP")
# 以下均为拟议场景参数，无独立法规效力。
PROFILES = {"1A": (50, 10, 10, 5, 15, "0.5"), "1B": (60, 20, 20, 8, 20, 1)}
DOSES = dict(sodium_acetate=100, methanol=50, PAC=80, FeCl3=60, PAM=2, NaClO=15)
CHECKS = dict(min_bod_cod="0.3", min_cod_tn=4, max_kwh_m3="0.5", max_kwh_kg_cod=2)
ZERO, HUNDRED, KILO = D("0"), D("100"), D("1000")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError(f"对象字段缺失或多余，必填 {', '.join(required) or '无'}")


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{key} 须用普通十进制，整数最多18位，小数最多12位")
    n = D(value)
    if not n.is_finite() or n < ZERO or n >= D("1E18") or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 超出非负数值范围")
    return n if n else ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("禁止科学计数法")
    return number(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def fmt(n):
    if n is None:
        return None
    value = n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def settings(data):
    grade = data["grade"]
    if grade not in tuple(PROFILES):
        raise ValueError("grade 限 1A 或 1B")
    moisture = number(data["moisture_limit_pct"], "moisture_limit_pct")
    if moisture not in (D("60"), D("80")):
        raise ValueError("含水率上限限 60 或 80")
    overrides = data.get("overrides", {})
    fields(overrides, (), (*CHECKS, "effluent_mg_l", "dose_mg_l"))

    def merged(base, custom):
        fields(custom, (), base)
        return {k: number(custom.get(k, v), k) for k, v in base.items()}

    result = merged(CHECKS, {k: overrides[k] for k in CHECKS if k in overrides})
    result["effluent_mg_l"] = merged(dict(zip(POLL, PROFILES[grade])), overrides.get("effluent_mg_l", {}))
    result["dose_mg_l"] = merged(DOSES, overrides.get("dose_mg_l", {}))
    result["moisture_limit_pct"] = moisture
    return result


def concentrations(obj):
    fields(obj, POLL)
    return {k: number(obj[k], k) for k in POLL}


def audit_day(row, limits, alerts):
    ident = row["id"]
    flow = number(row["flow_m3"], "flow_m3")
    if not flow:
        raise ValueError("日流量须大于零")
    incoming = concentrations(row["influent"])
    outgoing = concentrations(row["effluent"])

    def alert(code, item, level="WARNING"):
        alerts.append(dict(id=ident, level=level, code=code, item=item))

    pollutants = {}
    for k in POLL:
        a, b = incoming[k], outgoing[k]
        exceeded = b > limits["effluent_mg_l"][k]
        if exceeded:
            alert("EFFLUENT_HIGH", k, "CRITICAL")
        if b > a:
            alert("NEGATIVE_REMOVAL", k)
        if not a:
            alert("UNDEFINED", k)
        pollutants[k] = dict(in_mg_l=a, out_mg_l=b, exceeded=exceeded,
                             removal_pct=(a-b)*HUNDRED/a if a else None,
                             removed_kg=(a-b)*flow/KILO)

    def ratio(key, numerator, denominator):
        if denominator <= ZERO:
            alert("UNDEFINED", key)
            return None
        # Compare exact products before any division or presentation rounding.
        bound = limits[key] * denominator
        if key.startswith("min_"):
            if numerator < bound:
                alert("RATIO_LOW", key)
        elif numerator > bound:
            alert("ENERGY_HIGH", key)
        return numerator / denominator

    bod_cod = ratio("min_bod_cod", incoming["BOD5"], incoming["COD"])
    cod_tn = ratio("min_cod_tn", incoming["COD"], incoming["TN"])
    chemicals = row["chemicals"]
    if not isinstance(chemicals, list):
        raise ValueError("chemicals 须为数组")
    costs = {}
    total = ZERO
    for chem in chemicals:
        fields(chem, ("kind", "kg", "yuan_kg"))
        kind = chem["kind"]
        if kind not in tuple(DOSES) or kind in costs:
            raise ValueError("药剂种类无效或当日重复")
        kg = number(chem["kg"], "kg")
        price = number(chem["yuan_kg"], "yuan_kg")
        if kg*KILO > limits["dose_mg_l"][kind]*flow:
            alert("DOSE_HIGH", kind)
        cost = kg*price
        total += cost
        costs[kind] = dict(kg=kg, yuan_kg=price, mg_l=kg*KILO/flow,
                           yuan=cost, yuan_m3=cost/flow)

    power = number(row["aeration_kwh"], "aeration_kwh")
    specific = ratio("max_kwh_m3", power, flow)
    intensity = ratio("max_kwh_kg_cod", power, pollutants["COD"]["removed_kg"])
    wet = number(row["wet_sludge_kg"], "wet_sludge_kg")
    moisture = number(row["moisture_pct"], "moisture_pct")
    if moisture > HUNDRED:
        raise ValueError("含水率不得超过 100%")
    if moisture > limits["moisture_limit_pct"]:
        alert("MOISTURE_HIGH", "moisture_pct", "CRITICAL")
    dry = wet*(HUNDRED-moisture)/HUNDRED
    return dict(id=ident, date=row["date"], flow_m3=flow, pollutants=pollutants,
                bod_cod=bod_cod, cod_tn=cod_tn, chemicals=costs, chemical_yuan=total,
                chemical_yuan_m3=total/flow, aeration_kwh=power, kwh_m3=specific,
                kwh_kg_cod=intensity, wet_sludge_kg=wet, moisture_pct=moisture,
                dry_kg=dry, dry_kg_10000m3=dry*D("10000")/flow)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("grade", "moisture_limit_pct", "days"), ("overrides",))
        limits = settings(data)
        days = data["days"]
        if not isinstance(days, list) or not days:
            raise ValueError("days 须为非空数组")
        seen, previous = set(), ""
        results, alerts = [], []
        for row in days:
            fields(row, "id date flow_m3 influent effluent chemicals aeration_kwh wet_sludge_kg moisture_pct".split())
            ident, day = row["id"], row["date"]
            if not isinstance(ident, str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}", ident) or ident in seen:
                raise ValueError("日记录 ID 无效或重复")
            seen.add(ident)
            if not isinstance(day, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
                raise ValueError("日期格式须为 YYYY-MM-DD")
            if day <= previous:
                raise ValueError("日期必须严格递增")
            previous = date.fromisoformat(day).isoformat()
            results.append(audit_day(row, limits, alerts))
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, grade=data["grade"],
                      limits=limits, days=results, alerts=alerts)
        return json.loads(json.dumps(report, default=fmt))


def build_demo_data():
    def day(ident, stamp, cod, pac, energy, moisture):
        return dict(id=ident, date=stamp, flow_m3=10000,
                    influent=dict(zip(POLL, (300, 120, 200, 30, 40, 4))),
                    effluent=dict(zip(POLL, (cod, 8, 7, 3, 12, "0.4"))),
                    chemicals=[dict(kind=k, kg=q, yuan_kg=p) for k, q, p in
                               (("sodium_acetate", 400, 3), ("PAC", pac, 2),
                                ("PAM", 10, 20), ("NaClO", 80, 1))],
                    aeration_kwh=energy, wet_sludge_kg=5000, moisture_pct=moisture)
    return dict(grade="1A", moisture_limit_pct=80,
                days=[day("D1", "2025-01-01", 40, 500, 3000, 78),
                      day("D2", "2025-01-02", 55, 900, 6000, 81)])


LABELS = dict(EFFLUENT_HIGH="出水超限", MOISTURE_HIGH="含水率超限", ENERGY_HIGH="曝气能耗偏高",
              RATIO_LOW="进水比值偏低", NEGATIVE_REMOVAL="出水高于进水", UNDEFINED="分母非正，无法计算",
              DOSE_HIGH="药剂投加偏高")


def render_markdown(report):
    lim = report["limits"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部阈值均为{POLICY}，采用 {report['grade']} 档。",
             f"进水 BOD5/COD、COD/TN 下限分别为 {lim['min_bod_cod']}、{lim['min_cod_tn']}。"
             f"曝气上限为 {lim['max_kwh_m3']} kWh/m³、{lim['max_kwh_kg_cod']} kWh/kg COD 去除量。"
             f"含水率上限为 {lim['moisture_limit_pct']}%。", "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['item']} {LABELS[a['code']]} ({a['code']})")
    if not report["alerts"]:
        lines.append("无预警。")
    for d in report["days"]:
        lines += ["", f"## {d['date']} · `{d['id']}` · {d['flow_m3']} m³", "",
                  f"进水 BOD5/COD {d['bod_cod'] or '不可算'}，COD/TN {d['cod_tn'] or '不可算'}。", "",
                  "|污染物|进水 mg/L|出水 mg/L|上限 mg/L|去除率 %|去除 kg/d|出水判定|",
                  "|---|---:|---:|---:|---:|---:|---|"]
        for k, p in d["pollutants"].items():
            lines.append(f"|{k}|{p['in_mg_l']}|{p['out_mg_l']}|{lim['effluent_mg_l'][k]}|"
                         f"{p['removal_pct'] or '不可算'}|{p['removed_kg']}|{'超限' if p['exceeded'] else '未超限'}|")
        lines += ["", "|药剂|用量 kg|元/kg|投加 mg/L|上限 mg/L|元|元/m³|", "|---|---:|---:|---:|---:|---:|---:|"]
        for k, c in d["chemicals"].items():
            lines.append(f"|{k}|{c['kg']}|{c['yuan_kg']}|{c['mg_l']}|{lim['dose_mg_l'][k]}|{c['yuan']}|{c['yuan_m3']}|")
        lines += ["", f"药费共 {d['chemical_yuan']} 元，吨水药费 {d['chemical_yuan_m3']} 元/m³。",
                  "", f"曝气 {d['aeration_kwh']} kWh，{d['kwh_m3']} kWh/m³，"
                  f"每去除一千克 COD 耗电 {d['kwh_kg_cod'] or '不可算'} kWh。",
                  "", f"湿泥 {d['wet_sludge_kg']} kg，含水率 {d['moisture_pct']}%，"
                  f"干泥 {d['dry_kg']} kg，折合 {d['dry_kg_10000m3']} kg/万 m³。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或进出水数值冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        elif args.input == Path("-"):
            data = loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    if args.strict_exit and any(
        a["level"] in ("CRITICAL", "BLOCK") or a["code"] == "NEGATIVE_REMOVAL"
        for a in report["alerts"]
    ):
        return 2
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
