#!/usr/bin/env python3
"""矩形刀模拼版与分档核价。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "印刷包装纸箱/彩盒刀模拼版（Nesting）废边损耗率、纸张克重与油墨覆膜报价核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作拼版与核价辅助工具，不构成最终审计或生产放行依据。"
RUNS = tuple(map(D, ("500", "1000", "5000", "10000", "50000")))
FACTORS = {"none": D(1), "A": D("1.53"), "B": D("1.35"),
           "C": D("1.43"), "E": D("1.27")}
DEFAULTS = dict(warn_pct=30, critical_pct=45, min_margin_pct=15, target_pct=20)
COST_KEYS = ("gsm paper_kg ink_m2 coverage_pct laminate_m2 varnish_m2 "
             "die_m2 plate mold makeready")
GEOMETRY = "w h bleed gutter margin gripper"
ZERO = D(0)
PCT = D(100)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, low=0, high=1000000):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,7}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if not n.is_finite() or not low <= n <= high or n.as_tuple().exponent < -6:
        raise ValueError(f"{key} 超出 {low} 到 {high} 或超过六位小数")
    return n if n else ZERO


def fixed(n, quantum="0.000001"):
    n = n.quantize(D(quantum), rounding=ROUND_HALF_UP)
    return format(n if n else n.copy_abs(), "f")


def exact(n):
    return format(n.normalize() if n else ZERO, "f")


def nest(width, height, g, orientations):
    """把末端虚拟间距加入可用跨度，整除即得可放数量。"""
    gap = g["gutter"]
    x = width - 2 * g["margin"] + gap
    y = height - 2 * g["margin"] - g["gripper"] + gap
    a = g["w"] + 2 * g["bleed"] + gap
    b = g["h"] + 2 * g["bleed"] + gap
    best = dict(layout="no_fit", n_up=0, strips=[])

    def consider(label, axis, counts, capacities):
        strips = [dict(angle=angle, count=int(count), per_strip=int(cap))
                  for angle, count, cap in zip((0, 90), counts, capacities) if count and cap]
        total = sum((n * c for n, c in zip(counts, capacities)), ZERO)
        if total > best["n_up"]:
            best.update(layout=label, n_up=int(total), strips=strips, axis=axis)

    if x < min(a, b) or y < min(a, b):
        return best
    if 0 in orientations:
        consider("0", "rows", (y // b, ZERO), (x // a, ZERO))
    if 90 in orientations:
        consider("90", "rows", (ZERO, y // a), (ZERO, x // b))
    if len(orientations) == 2 and a != b:
        for axis, span, step0, step90, caps in (
            ("rows", y, b, a, (x // a, x // b)),
            ("columns", x, a, b, (y // b, y // a)),
        ):
            if not all(caps):
                continue
            # 固定正向条数后，剩余跨度尽量排满转向条。
            for i in range(1, int(span // step0) + 1):
                other = (span - D(i) * step0) // step90
                if not other:
                    break
                consider("mixed", axis, (D(i), other), caps)
    return best


def candidate(sheet, g, grain, c, gsm, policy, alerts):
    fields(sheet, "id w h grain")
    sid = sheet["id"]
    if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", sid):
        raise ValueError("纸张 id 无效")
    if sheet["grain"] not in ("w", "h"):
        raise ValueError("纸纹方向无效")
    allowed = (0, 90) if grain == "any" else ((0,) if grain == sheet["grain"] else (90,))
    w, h = (number(sheet[k], k, 1, 10000) for k in ("w", "h"))
    area = w * h / D(1000000)
    kg = area * gsm / 1000
    costs = dict(paper=kg * c["paper_kg"], ink=area * c["ink_m2"] * c["coverage_pct"] / PCT,
                 laminate=area * c["laminate_m2"], varnish=area * c["varnish_m2"],
                 die=area * c["die_m2"])
    row = dict(id=sid, **nest(w, h, g, allowed), area_m2=exact(area), kg=exact(kg),
               costs={k: exact(v) for k, v in costs.items()}, sheet_cost=exact(sum(costs.values())))
    if not row["n_up"]:
        alerts.append(dict(level="WARN", code="NO_FIT", id=sid))
        return row
    used = g["w"] * g["h"] * row["n_up"]
    waste = (w * h - used) * PCT
    row.update(util_pct=fixed(used * PCT / (w * h)), waste_pct=fixed(waste / (w * h)))
    if waste > policy["warn_pct"] * w * h:
        level = "CRITICAL" if waste > policy["critical_pct"] * w * h else "WARN"
        alerts.append(dict(level=level, code="TRIM_WASTE", id=sid))
    return row


def quote(q, feasible, c, policy, offer, alerts):
    setup = c["plate"] + c["mold"]

    def batch(row):
        up = D(row["n_up"])
        sheets = (q + up - 1) // up + c["makeready"]
        return sheets * D(row["sheet_cost"]) + setup, row["id"], sheets

    total, sid, sheets = min(map(batch, feasible))
    suggested = fixed(total * PCT / (q * (PCT - policy["target_pct"])))
    price = offer if offer is not None else D(suggested)
    revenue = price * q
    if not revenue or (revenue - total) * PCT < policy["min_margin_pct"] * revenue:
        alerts.append(dict(level="CRITICAL", code="LOW_MARGIN", id=sid, qty=int(q)))
    return dict(qty=int(q), id=sid, sheets=int(sheets), setup_unit=fixed(setup / q),
                total=exact(total), unit_cost=fixed(total / q), suggested=suggested,
                unit_quote=fixed(price), margin_pct=fixed((revenue - total) * PCT / revenue)
                if revenue else None)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "blank sheets costs", "policy offers")
    blank = data["blank"]
    fields(blank, GEOMETRY + " grain")
    if blank["grain"] not in ("w", "h", "any"):
        raise ValueError("坯料纹向无效")
    g = {k: number(blank[k], k, 1 if k in ("w", "h") else 0, 10000)
         for k in GEOMETRY.split()}
    sheets = data["sheets"]
    if not isinstance(sheets, list) or not 1 <= len(sheets) <= 32:
        raise ValueError("须提供 1 至 32 种纸张")
    raw = data["costs"]
    fields(raw, COST_KEYS, "flute medium_gsm factor")
    c = {k: number(raw[k], k, high=100 if k == "coverage_pct" else 1000000)
         for k in COST_KEYS.split()}
    if not c["gsm"] or not c["paper_kg"] or c["makeready"] % 1:
        raise ValueError("克重与公斤价须为正，调机张数须为整数")
    flute = raw.get("flute", "none")
    if flute not in tuple(FACTORS):
        raise ValueError("楞型无效")
    medium = number(raw.get("medium_gsm", 0), "medium_gsm")
    factor = number(raw.get("factor", FACTORS[flute]), "factor", 1, 3)
    if (flute == "none" and (medium or factor != 1)) or (flute != "none" and not medium):
        raise ValueError("楞型与芯纸克重或系数冲突")
    gsm = c["gsm"] + medium * factor
    params = data.get("policy", {})
    fields(params, "", " ".join(DEFAULTS))
    policy = {k: number(params.get(k, v), k, high=100) for k, v in DEFAULTS.items()}
    if policy["warn_pct"] >= policy["critical_pct"] or policy["target_pct"] == PCT:
        raise ValueError("废边阈值须递增，目标毛利率须小于 100%")
    offers = data.get("offers", {})
    fields(offers, "", " ".join(map(str, RUNS)))
    prices = {k: number(v, k) for k, v in offers.items()}
    if any(not v for v in prices.values()):
        raise ValueError("外部报价须为正")
    alerts = []
    rows = [candidate(s, g, blank["grain"], c, gsm, policy, alerts) for s in sheets]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("纸张 id 重复")
    feasible = [r for r in rows if r["n_up"]]
    if not feasible:
        alerts.append(dict(level="CRITICAL", code="NO_LAYOUT"))
    quotes = [quote(q, feasible, c, policy, prices.get(str(q)), alerts)
              for q in RUNS] if feasible else []
    return dict(title=TITLE, disclaimer=NOTICE, policy_tag=POLICY,
                policy={k: exact(v) for k, v in policy.items()}, flute=flute,
                factor=exact(factor), effective_gsm=exact(gsm), layouts=rows,
                quotes=quotes, alerts=alerts)


def build_demo_data():
    return dict(blank=dict(w=250, h=160, grain="any", bleed=3, gutter=4, margin=5, gripper=12),
                sheets=[dict(id="S1", w=787, h=1092, grain="h"),
                        dict(id="S2", w=520, h=680, grain="w"),
                        dict(id="S3", w=450, h=340, grain="h")],
                costs=dict(gsm=300, flute="E", medium_gsm=100, paper_kg="4.2",
                           ink_m2="0.6", coverage_pct=55, laminate_m2="0.35",
                           varnish_m2=0, die_m2="0.18", plate=360, mold=520, makeready=60),
                offers={"500": "1.50"})


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"{POLICY}。废边预警线 {p['warn_pct']}%，"
             f"严重线 {p['critical_pct']}%，最低毛利率 {p['min_margin_pct']}%，目标 {p['target_pct']}%。",
             "", f"楞型 {r['flute']}，展开系数 {r['factor']}，综合克重 {r['effective_gsm']} g/m²。",
             "", "## 拼版与单张成本（元）", "",
             "|纸张|布局|条带（角度×条数×每条件数）|拼数|利用率%|废边%|kg|纸/墨/膜/光油/模切|合计|",
             "|---|---|---|---:|---:|---:|---:|---|---:|"]
    for row in r["layouts"]:
        strips = " + ".join(f"{s['angle']}°×{s['count']}×{s['per_strip']}" for s in row["strips"])
        lines.append(f"|{row['id']}|{row['layout']} {row.get('axis','')}|{strips}|{row['n_up']}|"
                     f"{row.get('util_pct','—')}|{row.get('waste_pct','—')}|{row['kg']}|"
                     f"{'/'.join(row['costs'].values())}|{row['sheet_cost']}|")
    lines += ["", "## 分档报价（元）", "", "|件数|纸张|含调机张数|单件制版刀模|总成本|单位成本|建议价|核验价|毛利率%|",
              "|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["quotes"]:
        lines.append("|" + "|".join(str(v) if v is not None else "—" for v in row.values()) + "|")
    lines += ["", "## 风险提示", ""]
    labels = dict(NO_FIT="无法拼入", NO_LAYOUT="全无可行拼版，暂停报价",
                  TRIM_WASTE="废边超限", LOW_MARGIN="低于毛利底线或核验价为零")
    for a in r["alerts"]:
        scope = a.get("id", "") + (f" {a['qty']} 件" if "qty" in a else "")
        lines.append(f"- **{a['level']}** {scope} {a['code']} {labels[a['code']]}")
    return "\n".join(lines if r["alerts"] else lines + ["无预警。"])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(s):
    return number(s, "JSON 数字")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=literal,
            parse_float=literal, parse_constant=literal, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
