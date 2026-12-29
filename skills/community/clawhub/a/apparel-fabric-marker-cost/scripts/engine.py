#!/usr/bin/env python3
"""成衣单件用料、核价与验布复核。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "服装纺织面料克重缩水率、排料利用率（Marker Efficiency）与成衣 CMT 核价核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核价与验布复核，不构成最终审计、定价或验收结论。"
ZERO, H, KG = D("0"), D("100"), D("1000")
KINDS = ("shell", "lining", "interlining")
EXTRAS = ("washing", "embroidery", "testing", "freight")


def number(value, key="数值", *, positive=False, integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 格式无效，限整数部分15位、小数6位，禁用科学计数")
    n = D(raw)
    if n < ZERO or (positive and not n) or (integer and n != n.to_integral_value()):
        raise ValueError(f"{key} 范围或整数性错误")
    return n or ZERO


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 字段重复")
        obj[key] = value
    return obj


def loads(raw):
    return json.loads(raw, parse_float=number, parse_int=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(data, key, required, seen, empty=False):
    items = data[key]
    if not isinstance(items, list) or len(items) > 1000 or (not empty and not items):
        raise ValueError(f"{key} 数组长度无效")
    for item in items:
        fields(item, "id " + required)
        name = item["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,48}", name):
            raise ValueError(f"{key} ID 无效")
        if name in seen:
            raise ValueError(f"{key} ID 重复")
        seen.add(name)
        yield name, item


def rate(row, key):
    n = number(row[key], key)
    if n >= H:
        raise ValueError(f"{key} 必须小于100")
    return n


def fmt(n, step="0.000001"):
    rounded = n.quantize(D(step), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def fabric(row, sizes, floor, alerts):
    name, kind, unit = row["id"], row["kind"], row["unit"]
    if kind not in KINDS or unit not in ("m", "kg"):
        raise ValueError("面料类别或计价单位无效")
    areas = row["areas_m2"]
    if not isinstance(areas, dict) or areas.keys() != sizes.keys():
        raise ValueError("纸样面积必须与尺码逐一对应")
    total = sum(sizes.values(), ZERO)
    area = sum((ratio * number(areas[k], "areas_m2", positive=True)
                for k, ratio in sizes.items()), ZERO)
    width = number(row["width_m"], "width_m", positive=True)
    usable = width - number(row["selvedge_m"], "selvedge_m")
    gsm = number(row["gsm"], "gsm", positive=True)
    length = number(row["marker_m"], "marker_m", positive=True)
    price = number(row["price"], "price")
    retention = (H - rate(row, "warp_pct")) * (H - rate(row, "weft_pct")) / (H * H)
    yield_pct = H - rate(row, "end_pct") - rate(row, "defect_pct")
    if usable <= ZERO or yield_pct <= ZERO:
        raise ValueError("可用幅宽与扣损后可用比例必须为正")

    # 同乘经纬保留率，避免循环小数改变临界值判定。
    capacity = usable * length * retention
    if area > capacity:
        raise ValueError("缩水补偿后纸样超过排料面积")
    if area * H < capacity * floor:
        alerts.append(dict(level="WARN", code="LOW_MARKER", id=name))
    # 各净用量最后才做除法，避免每件面积的循环小数使半值向下偏移。
    net_m = area / (retention * total * usable)
    net_kg = area * gsm / (retention * total * KG)
    gross_m = length * H / (total * yield_pct)
    gross_kg = length * H * width * gsm / (total * yield_pct * KG)
    # 用原始分子计价，避免显示精度传递到金额。
    factor = width * gsm / KG if unit == "kg" else D("1")
    cost = money(length * H * factor * price / (total * yield_pct))
    return dict(id=name, kind=kind, usable_m=fmt(usable), pattern_m2=fmt(area / retention),
                marker_m2=fmt(usable * length), efficiency_pct=fmt(area * H / capacity),
                net_m=fmt(net_m), net_kg=fmt(net_kg),
                gross_m=fmt(gross_m), gross_kg=fmt(gross_kg), unit=unit,
                price=fmt(price), cost=fmt(cost)), cost


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "sizes fabrics trims cmt washing embroidery testing freight margin_pct quote rolls",
           "marker_floor_pct roll_limit")
    floor = number(data.get("marker_floor_pct", 80), "marker_floor_pct", positive=True)
    if floor > H:
        raise ValueError("排料下限超过100%")
    limit = number(data.get("roll_limit", 40), "roll_limit")
    seen = set()
    sizes = {k: number(r["ratio"], "ratio", positive=True, integer=True)
             for k, r in rows(data, "sizes", "ratio", seen)}
    alerts, fabrics, trims, rolls = [], [], [], []
    costs = dict.fromkeys(KINDS, ZERO)
    spec = ("kind areas_m2 width_m selvedge_m gsm marker_m warp_pct weft_pct "
            "end_pct defect_pct unit price")
    for name, row in rows(data, "fabrics", spec, seen):
        detail, cost = fabric(row, sizes, floor, alerts)
        fabrics.append(detail)
        costs[row["kind"]] += cost

    costs["trims"] = ZERO
    for name, row in rows(data, "trims", "qty price", seen, empty=True):
        qty = number(row["qty"], "qty", positive=True)
        price = number(row["price"], "price")
        cost = money(qty * price)
        costs["trims"] += cost
        trims.append(dict(id=name, qty=fmt(qty), price=fmt(price), cost=fmt(cost)))

    fields(data["cmt"], "sam minute_rate")
    sam = number(data["cmt"]["sam"], "sam", positive=True)
    minute = number(data["cmt"]["minute_rate"], "minute_rate")
    costs["cmt"] = money(sam * minute)
    for key in EXTRAS:
        costs[key] = money(number(data[key], key))
    base = sum(costs.values(), ZERO)
    margin = rate(data, "margin_pct")
    fob = money(base * H / (H - margin))
    quote = money(number(data["quote"], "quote"))
    costs.update(base=base, margin_pct=margin, profit=fob - base, fob=fob,
                 quote=quote, delta=quote - fob)
    if quote > fob:
        alerts.append(dict(level="WARN", code="ABOVE_FOB", id=None))

    for name, row in rows(data, "rolls", "length_yd width_in points", seen, empty=True):
        length = number(row["length_yd"], "length_yd", positive=True)
        width = number(row["width_in"], "width_in", positive=True)
        points = number(row["points"], "points", integer=True)
        numerator = points * D("3600")
        denominator = length * width
        reject = numerator > limit * denominator
        if reject:
            alerts.append(dict(level="CRITICAL", code="ROLL_REJECT", id=name))
        rolls.append(dict(id=name, points=fmt(points), area_yd2=fmt(denominator / D("36")),
                          points_per_100yd2=fmt(numerator / denominator), reject=reject))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, marker_floor_pct=fmt(floor),
                roll_limit=fmt(limit), garments=fmt(sum(sizes.values(), ZERO)),
                fabrics=fabrics, trims=trims, costs={k: fmt(v) for k, v in costs.items()},
                rolls=rolls, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{POLICY}。排料下限 {r['marker_floor_pct']}%，每百平方码上限 {r['roll_limit']} 分，"
             "报价高于 FOB 时提示。", "", "## 风险提示", ""]
    messages = {"LOW_MARKER": "排料利用率偏低", "ABOVE_FOB": "报价高于基准",
                "ROLL_REJECT": "验布超限，建议拒收"}
    for a in r["alerts"]:
        identifier = f" `{a['id']}`" if a["id"] is not None else ""
        lines.append(f"- **{a['level']}**{identifier} {messages[a['code']]}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", f"## 单件用料（每版 {r['garments']} 件）", "",
              "|面料|类别|可用幅宽 m|效率 %|净 m|毛 m|净 kg|毛 kg|单价/单位|金额|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for f in r["fabrics"]:
        lines.append("|`{id}`|{kind}|{usable_m}|{efficiency_pct}|{net_m}|{gross_m}|"
                     "{net_kg}|{gross_kg}|{price}/{unit}|{cost}|".format(**f))
    lines += ["", "## 辅料明细", ""]
    for t in r["trims"]:
        lines.append("- `{id}`　{qty} × {price} = {cost}".format(**t))
    labels = "面布 里布 衬布 辅料 CMT人工 水洗 绣花 检测 运费 合计 毛利率(%) 毛利 FOB基准 供应商报价 报价减基准"
    lines += ["", "## 单件核价（元）", "", "|项目|数值|", "|---|---:|"]
    lines.extend(f"|{label}|{v}|" for label, v in zip(labels.split(), r["costs"].values(), strict=True))
    lines += ["", "## 四分制验布", "", "|卷号|面积 yd²|罚分|分/百平方码|建议|", "|---|---:|---:|---:|---|"]
    for roll in r["rolls"]:
        lines.append("|`{id}`|{area_yd2}|{points}|{points_per_100yd2}|".format(**roll)
                     + ("拒收|" if roll["reject"] else "未超限|"))
    return "\n".join(lines)


def demo():
    shell = dict(id="面料A", kind="shell", areas_m2={"S": "1.4", "M": "1.6"},
                 width_m="1.5", selvedge_m="0.04", gsm=220, marker_m="4.5",
                 warp_pct=3, weft_pct=2, end_pct=2, defect_pct=1, unit="kg", price=32)
    lining = dict(shell, id="里料B", kind="lining", areas_m2={"S": "0.8", "M": "0.9"},
                  marker_m="2.3", gsm=90, unit="m", price=6)
    return dict(sizes=[dict(id="S", ratio=1), dict(id="M", ratio=2)], fabrics=[shell, lining],
                trims=[dict(id="拉链", qty=1, price="1.5"), dict(id="纽扣", qty=4, price="0.2")],
                cmt=dict(sam=25, minute_rate="0.6"), washing=2, embroidery=1, testing="0.5",
                freight=1, margin_pct=15, quote=55,
                rolls=[dict(id="卷A", length_yd=100, width_in=54, points=60),
                       dict(id="卷B", length_yd=100, width_in=54, points=61)])


def main(argv=None):
    parser = argparse.ArgumentParser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 1 if exc.code else 0
    try:
        data = demo() if args.demo else loads(Path(args.input).read_text(encoding="utf-8"))
        result = calculate(data)
        print(render_markdown(result) if args.format == "md"
              else json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in result["alerts"]) else 0
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
