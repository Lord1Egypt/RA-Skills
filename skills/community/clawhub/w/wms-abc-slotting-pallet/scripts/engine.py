#!/usr/bin/env python3
"""WMS 货位、单托码放与库容审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "智能仓储 WMS ABC 动销货位优化、托盘体积码放利用率与库容周转健康审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计结论或承载安全许可。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
DEFAULTS = dict(a_pct="80", b_pct="95", golden_m="15", golden_level="2",
                congestion_pct="85", severe_pct="90")
SKU = "picks cube_m3 distance_m level bins avg_units outbound"
PALLET = "length_mm width_mm height_mm carton_l_mm carton_w_mm carton_h_mm carton_kg pallet_kg rack_kg cartons"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, *, whole=False, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n < D("1000000000")
            or n.as_tuple().exponent < -6 or (whole and n != n.to_integral_value())
            or (not allow_zero and not n)):
        raise ValueError(f"{key} 数值超界、精度错误或不符合计数要求")
    return n if n else ZERO


def fixed(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def plain(n):
    return format(n.normalize(), "f")


def policy_values(obj):
    fields(obj, "", " ".join(DEFAULTS))
    p = {k: number(obj.get(k, v), k, whole=k == "golden_level", allow_zero=k == "golden_m")
         for k, v in DEFAULTS.items()}
    if not (p["a_pct"] < p["b_pct"] < HUNDRED
            and p["congestion_pct"] < p["severe_pct"] < HUNDRED):
        raise ValueError("ABC 与拥堵阈值分别须严格递增且小于 100")
    return p


def parse_skus(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("skus 须有 1 至 10000 条")
    seen = set()
    result = []
    for row in rows:
        fields(row, "id " + SKU)
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key) or key in seen:
            raise ValueError("SKU 标识无效或重复")
        seen.add(key)
        r = {k: number(row[k], k, whole=k in ("bins", "level", "picks", "outbound"),
                       allow_zero=k in ("distance_m", "picks", "outbound")) for k in SKU.split()}
        if r["picks"] > r["outbound"] or bool(r["picks"]) != bool(r["outbound"]):
            raise ValueError("拣选次数与出库件数冲突")
        r["id"] = key
        r["coi"] = r["cube_m3"] / r["picks"] if r["picks"] else None
        result.append(r)
    return sorted(result, key=lambda r: (-r["picks"], r["coi"] or ZERO, r["id"]))


def pallet_report(obj, alert):
    fields(obj, PALLET)
    p = {k: number(obj[k], k, whole=k == "cartons", allow_zero=k == "cartons")
         for k in PALLET.split()}
    length, width, height = (p[k] for k in ("length_mm", "width_mm", "height_mm"))
    x, y, z = (p[k] for k in ("carton_l_mm", "carton_w_mm", "carton_h_mm"))
    normal = (length // x) * (width // y)
    rotated = (length // y) * (width // x)
    per = max(normal, rotated)
    count, kg = p["cartons"], p["carton_kg"]
    weight = count * kg
    limit = min(p["pallet_kg"], p["rack_kg"])
    by_height = height // z
    capacity = min(per * by_height, limit // kg)
    full = capacity // per if per else ZERO
    if count > per * by_height:
        alert("CRITICAL", "NO_SPACE", "计划箱数超过几何容量")
    for key, code, label in (("pallet_kg", "PALLET_OVER", "托盘"), ("rack_kg", "RACK_OVER", "货架")):
        if weight > p[key]:
            alert("CRITICAL", code, f"计划净重超过{label}净载限额")
    cube = x * y * z * HUNDRED
    space = length * width * height
    return dict(layer_0=plain(normal), layer_90=plain(rotated), orientation_deg="90" if rotated > normal else "0",
                per_layer=plain(per), height_layers=plain(by_height), full_layers=plain(full),
                top_cartons=plain(capacity - full * per), max_cartons=plain(capacity),
                cartons=plain(count), weight_kg=plain(weight), limit_kg=plain(limit),
                weight_pct=fixed(weight * HUNDRED / limit), volume_pct=fixed(count * cube / space),
                max_volume_pct=fixed(capacity * cube / space))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "days total_bins skus pallet", "policy")
    days = number(data["days"], "days", whole=True)
    total = number(data["total_bins"], "total_bins", whole=True)
    p = policy_values(data.get("policy", {}))
    rows = parse_skus(data["skus"])
    used = sum((r["bins"] for r in rows), ZERO)
    if used > total:
        raise ValueError("占用货位超过总货位")
    picks = sum((r["picks"] for r in rows), ZERO)
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if used * HUNDRED > total * p["severe_pct"]:
        alert("CRITICAL", "SEVERE_CONGESTION", "超过高档蜂窝拥堵阈值")
    elif used * HUNDRED > total * p["congestion_pct"]:
        alert("CRITICAL", "CONGESTION", "超过蜂窝拥堵阈值")
    prior = saved = dead = ZERO
    items = []
    for r in rows:
        freq = r["picks"]
        grade = "C"
        if not freq:
            dead += r["bins"]
        elif prior * HUNDRED < picks * p["a_pct"]:
            grade = "A"
        elif prior * HUNDRED < picks * p["b_pct"]:
            grade = "B"
        prior += freq
        far = r["distance_m"] > p["golden_m"]
        high = r["level"] > p["golden_level"]
        gain = ZERO
        if grade == "A" and (far or high):
            reason = "远且高" if far and high else "远" if far else "高"
            alert("CRITICAL" if far and high else "WARN", "GOLDEN_ZONE", f"{r['id']} A 类货位偏{reason}")
            if far:
                gain = (r["distance_m"] - p["golden_m"]) * D("2") * freq
        saved += gain
        items.append(dict(id=r["id"], grade=grade, picks=plain(freq),
                          coi=fixed(r["coi"], "0.000001") if freq else None,
                          turnover_days=fixed(r["avg_units"] * days / r["outbound"]) if freq else None,
                          far=far, high=high, saved_m=plain(gain)))
    capacity = dict(total_bins=plain(total), used_bins=plain(used), occupancy_pct=fixed(used * HUNDRED / total),
                    dead_bins=plain(dead), dead_share_pct=fixed(dead * HUNDRED / used))
    pallet = pallet_report(data["pallet"], alert)
    return dict(title=TITLE, policy=TAG, thresholds={k: plain(v) for k, v in p.items()},
                disclaimer=NOTICE, days=plain(days), capacity=capacity, skus=items,
                saved_m=plain(saved), pallet=pallet, alerts=alerts)


def render_markdown(r):
    c, p = r["capacity"], r["pallet"]
    lines = [f"# {TITLE}", "", NOTICE, "", TAG + "　" + "，".join(
        f"{k}={v}" for k, v in r["thresholds"].items()), "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 库容与动销", "",
              f"占用 {c['used_bins']}/{c['total_bins']} 位（{c['occupancy_pct']}%），"
              f"零动销 {c['dead_bins']} 位，占已用位 {c['dead_share_pct']}%。",
              f"{r['days']} 天内预计可缩短往返距离 {r['saved_m']} 米。", "",
              "|SKU|分级|拣选次数|COI (m³/次)|周转天数|可减少米数|", "|---|---|---:|---:|---:|---:|"]
    for s in r["skus"]:
        lines.append(f"|{s['id']}|{s['grade']}|{s['picks']}|{s['coi'] or '—'}|"
                     f"{s['turnover_days'] or '—'}|{s['saved_m']}|")
    lines += ["", "## 单托码放", "",
              f"0° / 90° 每层 {p['layer_0']} / {p['layer_90']} 箱，选 {p['orientation_deg']}°。"
              f"限高允许 {p['height_layers']} 层，综合可放 {p['full_layers']} 满层另加 "
              f"{p['top_cartons']} 箱，共 {p['max_cartons']} 箱，体积利用率 {p['max_volume_pct']}%。",
              f"计划 {p['cartons']} 箱，体积利用率 {p['volume_pct']}%，"
              f"净重 {p['weight_kg']}/{p['limit_kg']} kg（{p['weight_pct']}%）。"]
    return "\n".join(lines)


def build_demo_data():
    return dict(days=30, total_bins=100, skus=[
        dict(id="X1", picks=60, cube_m3=3, distance_m=35, level=4, bins=40, avg_units=120, outbound=180),
        dict(id="X2", picks=20, cube_m3=2, distance_m=18, level=2, bins=20, avg_units=60, outbound=80),
        dict(id="X3", picks=20, cube_m3=4, distance_m=10, level=1, bins=20, avg_units=40, outbound=60),
        dict(id="X4", picks=0, cube_m3=1, distance_m=50, level=5, bins=12, avg_units=30, outbound=0)],
        pallet=dict(length_mm=1200, width_mm=1000, height_mm=1200, carton_l_mm=500,
                    carton_w_mm=400, carton_h_mm=300, carton_kg=20, pallet_kg=450, rack_kg=400, cartons=22))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def numeric_token(token):
    if "e" in token.lower() or len(token) > 17:
        raise ValueError("仅接受限长定点数")
    return D(token)


def invalid_constant(token):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read().decode("utf-8-sig") if str(args.input) == "-" else args.input.read_text(encoding="utf-8-sig")
            data = json.loads(raw, object_pairs_hook=unique_object, parse_float=numeric_token,
                              parse_int=numeric_token, parse_constant=invalid_constant)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
