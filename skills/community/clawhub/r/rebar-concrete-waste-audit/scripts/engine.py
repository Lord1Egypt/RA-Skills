#!/usr/bin/env python3
"""按材料批次和楼层核对钢筋、混凝土用量。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "建筑施工混凝土配合比、钢筋理论重量（0.00617·d²）与实耗损耗率偏差审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅供工程量与成本辅助复核，不构成最终审计、质量鉴定或舞弊认定。"
ZERO, HUNDRED = D("0"), D("100")
DEFAULTS = dict(short_pct="4", scrap_pct="3", waste_pct="3", severe_pct="5",
                under_pct="1", max_wc="0.5", min_binder="300")
LABELS = ("id", "building", "floor")
COMMON = " ".join(LABELS) + " unit_price"
STEEL = "diameter_mm total_length_m ticket_kg drawing_kg issued_kg"
POUR = "drawing_m3 delivered_m3 water_kg_m3 cement_kg_m3 binder_kg_m3"


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，请核对输入结构")


def number(value, key, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 最多 12 位整数和 6 位小数，请用普通十进制")
    n = D(value)
    if n < ZERO or (not allow_zero and not n):
        raise ValueError(f"{key} " + ("不得为负" if allow_zero else "必须为正"))
    return n or ZERO


def policy(overrides):
    fields(overrides, (), DEFAULTS)
    p = {k: number(v, k, k.endswith("_pct")) for k, v in (DEFAULTS | overrides).items()}
    if any(v >= HUNDRED for k, v in p.items() if k.endswith("_pct")):
        raise ValueError("百分数必须小于 100")
    if p["waste_pct"] >= p["severe_pct"]:
        raise ValueError("混凝土严重阈值须大于预警阈值")
    if p["max_wc"] > D("1"):
        raise ValueError("max_wc 不得大于 1")
    return p


def fixed(n, places):
    rounded = n.quantize(D(places), rounding=ROUND_HALF_UP)
    return format(rounded or abs(rounded), "f")


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def audit_row(row, kind, p, alerts):
    steel = kind == "rebar"
    keys = STEEL if steel else POUR
    fields(row, (COMMON + " " + keys).split())
    for k in LABELS:
        if not isinstance(row[k], str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,32}", row[k]):
            raise ValueError(f"{k} 须为有效脱敏标识")
    v = {k: number(row[k], k) for k in ("unit_price " + keys).split()}
    out = dict(row, **v)

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(id=row["id"], level=level, code=code, message=message))

    if steel:
        d = v["diameter_mm"]
        if not D("6") <= d <= D("40") or d != d.to_integral_value():
            raise ValueError("直径须为 6 至 40 的整数毫米")
        mass = D("0.00617") * d * d * v["total_length_m"]
        diff = (v["ticket_kg"] - mass) * HUNDRED
        out.update(theoretical_kg=mass, deviation_pct=fixed(diff / mass, "0.000001"))
        if diff < -p["short_pct"] * mass:
            alert("SHORT_WEIGHT", "磅单短重超限，复核质量及舞弊风险")
        actual, base, limit = v["issued_kg"], v["drawing_kg"], p["scrap_pct"]
    else:
        water, cement, binder = (v[k] for k in ("water_kg_m3", "cement_kg_m3", "binder_kg_m3"))
        if binder < cement:
            raise ValueError("胶凝材料总量不能小于水泥量")
        out["wc"] = fixed(water / cement, "0.000001")
        water_limit = p["max_wc"] * cement
        if water > water_limit:
            alert("HIGH_WC", f"水灰比超限，按原值比较 {plain(water)} > "
                  f"{plain(p['max_wc'])} × {plain(cement)} = {plain(water_limit)}（kg/m³）")
        if binder < p["min_binder"]:
            alert("LOW_BINDER", "每立方米胶凝材料不足")
        actual, base, limit = v["delivered_m3"], v["drawing_m3"], p["waste_pct"]

    # Compare products before rounding recurring quotients for display.
    delta = (actual - base) * HUNDRED
    out["loss_pct"] = fixed(delta / base, "0.000001")
    if steel:
        if delta > base * limit:
            alert("SCRAP", "钢筋领用损耗超限", "WARNING")
    elif delta < -base * p["under_pct"]:
        alert("UNDER_POUR", "送方偏少，核查是否欠浇")
    elif delta > base * p["severe_pct"]:
        alert("SEVERE_WASTE", "混凝土超耗严重")
    elif delta > base * limit:
        alert("WASTE", "混凝土超耗", "WARNING")
    excess = max(ZERO, (delta - base * limit) / HUNDRED)
    out["excess_kg" if steel else "excess_m3"] = excess
    out["cost_exact"] = excess * v["unit_price"]
    return out


def summary(rebar, concrete):
    total = rebar + concrete
    return dict(rebar_exact=rebar, concrete_exact=concrete, total_exact=total,
                total_yuan=fixed(total, "0.01"))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, (), ("policy", "rebar", "concrete"))
        p = policy(data.get("policy", {}))
        alerts, seen, groups = [], set(), {}
        report = dict(title=TITLE, policy_status=TAG, disclaimer=NOTE, policy=p,
                      rebar=[], concrete=[], alerts=alerts, floors=[])
        for kind in ("rebar", "concrete"):
            rows = data.get(kind, [])
            if not isinstance(rows, list) or len(rows) > 10000:
                raise ValueError(f"{kind} 需要至多 10000 条记录的数组")
            for row in rows:
                result = audit_row(row, kind, p, alerts)
                if result["id"] in seen:
                    raise ValueError("记录 id 重复")
                seen.add(result["id"])
                report[kind].append(result)
                group = groups.setdefault((row["building"], row["floor"]),
                                          dict(rebar=ZERO, concrete=ZERO))
                group[kind] += result["cost_exact"]
        if not seen:
            raise ValueError("至少需要一条材料记录")
        for (building, floor), costs in groups.items():
            report["floors"].append(dict(building=building, floor=floor, **summary(**costs)))
        report["totals"] = summary(*(sum((g[k] for g in groups.values()), ZERO)
                                     for k in ("rebar", "concrete")))
        return report


def build_demo_data():
    steel = dict(id="R1", building="甲栋", floor="F1", diameter_mm=20, total_length_m=1000,
                 ticket_kg=2350, drawing_kg=2300, issued_kg=2400, unit_price="4.2")
    pour = dict(id="C1", building="甲栋", floor="F1", drawing_m3=100, delivered_m3=106,
                water_kg_m3=165, cement_kg_m3=320, binder_kg_m3=360, unit_price=420)
    return dict(rebar=[steel, dict(steel, id="R2", floor="F2", ticket_kg=2468, issued_kg=2320)],
                concrete=[pour, dict(pour, id="C2", floor="F2", delivered_m3=104, water_kg_m3=160)])


def render_markdown(r):
    p = {k: plain(v) for k, v in r["policy"].items()}
    lines = ["# " + TITLE, "", NOTE, "", "## 阈值（" + TAG + "）", "",
             f"钢筋短重容差 {p['short_pct']}%，领用损耗上限 {p['scrap_pct']}%。",
             f"混凝土超耗预警 {p['waste_pct']}%，严重 {p['severe_pct']}%，欠浇容差 {p['under_pct']}%。",
             f"水灰比上限 {p['max_wc']}，胶凝材料下限 {p['min_binder']} kg/m³。",
             "", "## 复核事项", ""]
    lines.extend("- **{level}** `{id}` {code}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")

    def cell(key, value):
        # Valid labels exclude backticks but may contain Markdown emphasis markers.
        if key in LABELS:
            return f"`{value}`"
        return plain(value) if isinstance(value, D) else value

    def table(title, headers, keys, rows):
        if not rows:
            return
        columns = keys.split()
        lines.extend(["", "## " + title, "", "|" + headers + "|", "|" + "---|" * len(columns)])
        for row in rows:
            lines.append("|" + "|".join(cell(k, row[k]) for k in columns) + "|")

    table("钢筋（kg）", "编号|栋|层|直径 mm|长度 m|理论|磅单|偏差 %|图纸|领用|损耗 %|超额|元/kg|超耗元",
          "id building floor diameter_mm total_length_m theoretical_kg ticket_kg deviation_pct "
          "drawing_kg issued_kg loss_pct excess_kg unit_price cost_exact", r["rebar"])
    table("混凝土（m³，配料为 kg/m³）", "编号|栋|层|图纸|送方|损耗 %|水|水泥|胶凝材料|水灰比|超额|元/m³|超耗元",
          "id building floor drawing_m3 delivered_m3 loss_pct water_kg_m3 cement_kg_m3 "
          "binder_kg_m3 wc excess_m3 unit_price cost_exact", r["concrete"])
    table("分层超耗成本（元）", "栋|层|钢筋|混凝土|精确合计|合计到分",
          "building floor rebar_exact concrete_exact total_exact total_yuan", r["floors"])
    lines.extend(["", "按超出允许损耗的部分计价，合计 **" + r["totals"]["total_yuan"] + " 元**。"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_numeric(token):
    if "e" in token.lower():
        raise ValueError("不接受指数形式")
    return number(token, "JSON 数值", True)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_numeric, parse_float=parse_numeric, parse_constant=parse_numeric)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=plain, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
