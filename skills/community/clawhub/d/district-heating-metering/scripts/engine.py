#!/usr/bin/env python3
"""集中供热热量计量与分摊，离线单期试算。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "集中供热热量计量与分摊"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助试算，须由专业人员复核，不作为最终结算或审计结论。"
ZERO = D("0")
CENT = D("0.01")
HEAT = D("0.000000000000000001")


def numeric_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅支持普通十进制，整数部分最多18位，小数最多6位")
    return D(token)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为数值")
    n = numeric_token(str(value))
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 超出范围")
    return n.copy_abs()


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(items, key):
    if not isinstance(items, list) or not 1 <= len(items) <= 100000:
        raise ValueError(f"{key} 须为非空数组，最多十万项")
    return items


def timestamp(s):
    if not isinstance(s, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", s):
        raise ValueError("时间格式应为 YYYY-MM-DDTHH:MM:SS")
    return datetime.fromisoformat(s)


def supply(items):
    previous = None
    total = ZERO
    details = []
    for row in rows(items, "intervals"):
        fields(row, "start end flow_kg_s supply_kj_kg return_kj_kg")
        start, end = timestamp(row["start"]), timestamp(row["end"])
        if start >= end or (previous is not None and previous != start):
            raise ValueError("区间须正向、有序、连续且不重叠")
        previous = end
        delta = end - start
        seconds = D(delta.days) * D("86400") + D(delta.seconds)
        flow = number(row["flow_kg_s"], "flow_kg_s")
        diff = number(row["supply_kj_kg"], "supply_kj_kg") - number(
            row["return_kj_kg"], "return_kj_kg")
        if diff < ZERO:
            raise ValueError("供水焓低于回水焓")
        heat = seconds * flow * diff / D("1000000")
        total += heat
        details.append(dict(start=row["start"], end=row["end"], seconds=plain(seconds),
                            flow_kg_s=plain(flow), delta_kj_kg=plain(diff), gj=plain(heat)))
    return total, details


def split(total, weights, quantum):
    """按户号顺序对累计份额舍入，再取差，末户闭合。"""
    denominator = sum(weights, ZERO)
    if not total:
        return [ZERO] * len(weights)
    if not denominator:
        raise ValueError("非零分摊额缺少有效权重")
    cumulative = previous = ZERO
    result = []
    for weight in weights:
        cumulative += weight
        target = (total * cumulative / denominator).quantize(quantum, rounding=ROUND_HALF_UP)
        result.append(target - previous)
        previous = target
    return result


def calculate(data):
    with localcontext() as ctx:
        # 18+6 位输入，最长日期跨度 12 位秒数，累计及交叉乘积保留保护位。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "intervals users fixed_yuan price_yuan_gj fixed_by loss_by loss_limit_pct")
    delivered, intervals = supply(data["intervals"])
    fixed = number(data["fixed_yuan"], "fixed_yuan")
    price = number(data["price_yuan_gj"], "price_yuan_gj")
    limit = number(data["loss_limit_pct"], "loss_limit_pct")
    if fixed.as_tuple().exponent < -2 or limit > D("100"):
        raise ValueError("固定费最多两位小数，公损率上限不得超过100%")
    if data["fixed_by"] not in ("area", "equal") or data["loss_by"] not in ("area", "metered"):
        raise ValueError("分摊规则无效")

    users = {}
    for row in rows(data["users"], "users"):
        fields(row, "id area_m2", "metered_gj")
        uid = row["id"]
        if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", uid):
            raise ValueError("户号格式无效")
        if uid in users:
            raise ValueError("户号重复")
        area = number(row["area_m2"], "area_m2", positive=True)
        reading = row.get("metered_gj")
        users[uid] = (area, None if reading is None else number(reading, "metered_gj"))

    ids = sorted(users)
    missing = [i for i in ids if users[i][1] is None]
    areas = [users[i][0] for i in ids]
    readings = [users[i][1] for i in ids]
    known = sum((v for v in readings if v is not None), ZERO)
    alerts = []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, intervals=intervals,
                  fixed_by=data["fixed_by"], loss_by=data["loss_by"], loss_limit_pct=plain(limit),
                  fixed_yuan=money(fixed), price_yuan_gj=plain(price), delivered_gj=plain(delivered),
                  known_gj=plain(known), missing_ids=missing, loss_gj=None, loss_pct=None,
                  variable_yuan=None, total_yuan=None, allocations=[], alerts=alerts)

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    if missing:
        alert("MISSING_READING", "分户缺读，暂停分摊")
    if known > delivered:
        alert("METER_CONFLICT", "已读合计超过供热量，暂停分摊")
    if alerts:
        return report

    loss = delivered - known
    report["loss_gj"] = plain(loss)
    if delivered:
        ratio = loss * D("100") / delivered
        report["loss_pct"] = plain(ratio.quantize(D("0.000001"), rounding=ROUND_HALF_UP))
        if loss * D("100") > limit * delivered:
            alert("LOSS_EXCEEDED", "公损率超过拟议上限，分摊仅供复核")
    else:
        alert("ZERO_DELIVERY", "供热量为零，公损率无定义", "WARNING")

    weights = areas if data["loss_by"] == "area" else readings
    if loss and not sum(weights, ZERO):
        alert("NO_LOSS_BASIS", "有公损但分表合计为零，暂停分摊")
        return report

    losses = split(loss, weights, HEAT)
    fixed_parts = split(fixed, areas if data["fixed_by"] == "area" else [D("1")] * len(ids), CENT)
    variable = (delivered * price).quantize(CENT, rounding=ROUND_HALF_UP)
    # 将计量与公损份额通分，避免按展示用的舍入热量计费。
    basis = sum(weights, ZERO)
    charge_weights = [v * basis + loss * w for v, w in zip(readings, weights)]
    variable_parts = split(variable, charge_weights, CENT)
    report.update(variable_yuan=money(variable), total_yuan=money(fixed + variable))
    for i, uid in enumerate(ids):
        report["allocations"].append(dict(
            id=uid, area_m2=plain(areas[i]), metered_gj=plain(readings[i]),
            loss_gj=plain(losses[i]), billed_gj=plain(readings[i] + losses[i]),
            fixed_yuan=money(fixed_parts[i]), variable_yuan=money(variable_parts[i]),
            total_yuan=money(fixed_parts[i] + variable_parts[i])))
    return report


def build_demo_data():
    return dict(intervals=[
        dict(start="2025-01-01T00:00:00", end="2025-01-01T01:00:00",
             flow_kg_s=10, supply_kj_kg=340, return_kj_kg=240),
        dict(start="2025-01-01T01:00:00", end="2025-01-01T02:00:00",
             flow_kg_s=8, supply_kj_kg=345, return_kj_kg=245)],
        users=[dict(id="A", area_m2=80, metered_gj="2.4"),
               dict(id="B", area_m2=120, metered_gj="3")],
        fixed_yuan="20.01", price_yuan_gj="28.5", fixed_by="area",
        loss_by="metered", loss_limit_pct=10)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"分摊规则、价格及阈值均为{POLICY}。",
             f"固定费 {r['fixed_yuan']} 元（{r['fixed_by']}），单价 {r['price_yuan_gj']} 元/GJ，"
             f"公损按 {r['loss_by']} 分配，上限 {r['loss_limit_pct']}%。", "", "## 复核提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    if r["missing_ids"]:
        lines.append("缺读户号 " + "、".join(f"`{i}`" for i in r["missing_ids"]))
    lines += ["", "## 供热区间", "", "|开始|结束|秒|流量 kg/s|焓差 kJ/kg|热量 GJ|",
              "|---|---|---:|---:|---:|---:|"]
    for row in r["intervals"]:
        lines.append("|" + "|".join(row.values()) + "|")
    pct = "未计算" if r["loss_pct"] is None else r["loss_pct"] + "%"
    lines += ["", f"供热 {r['delivered_gj']} GJ，已读 {r['known_gj']} GJ，"
              f"公损（GJ）{r['loss_gj'] or '未计算'}，公损率 {pct}。"]
    if r["allocations"]:
        lines += ["", "## 分户试算（热量 GJ，费用元）", "",
                  "|户号|面积 m²|计量|公损|计费热量|固定费|变动费|合计|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for row in r["allocations"]:
            lines.append("|" + "|".join(f"`{v}`" if k == "id" else v
                                        for k, v in row.items()) + "|")
        lines += ["", f"变动费 {r['variable_yuan']} 元，合计 {r['total_yuan']} 元。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="输入 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=numeric_token, parse_float=numeric_token, parse_constant=numeric_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
