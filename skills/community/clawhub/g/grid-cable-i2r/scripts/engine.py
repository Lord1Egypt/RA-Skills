#!/usr/bin/env python3
"""馈线分段铜损电费核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "馈线分段铜损电费核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不作为最终审计或结算依据。"
ZERO = D("0")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,24}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅接受普通十进制数，整数最多24位，小数最多18位")
    value = D(token)
    return value if value else ZERO


def number(value, field, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{field} 数值无效")
        result = value if value else ZERO
    else:
        result = parse_number(str(value))
    if not signed and result < ZERO:
        raise ValueError(f"{field} 不得为负")
    return result


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段必须恰为 {keys}")


def records(obj, key):
    rows = obj[key]
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 必须为非空数组")
    return rows


def identifier(row, key, seen):
    value = row[key]
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", value):
        raise ValueError(f"{key} 标识无效")
    if value in seen:
        raise ValueError(f"{key} 重复")
    seen.add(value)
    return value


def display(value, scale=None):
    if scale is not None:
        value = value.quantize(D(scale), rounding=ROUND_HALF_UP)
    if not value:
        return "0"
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def calculate(data):
    # 单项费用最多含七个十进制因子，每个最多42位，预留求和及单位换算位数。
    with localcontext() as context:
        context.prec = 340
        context.rounding = ROUND_HALF_UP
        fields(data, "segments")
        rows, alerts = [], []
        seen = set()
        energy_total = cost_total = ZERO
        for segment in records(data, "segments"):
            fields(segment, "segment_id r_ref_ohm alpha_per_c intervals")
            sid = identifier(segment, "segment_id", seen)
            ref = number(segment["r_ref_ohm"], "r_ref_ohm", signed=True)
            alpha = number(segment["alpha_per_c"], "alpha_per_c")
            previous_start = latest_end = ZERO
            latest_id = None
            ids = set()
            for item in records(segment, "intervals"):
                fields(item, "interval_id start_hour hours phase_a delta_c tariff")
                iid = identifier(item, "interval_id", ids)
                start = number(item["start_hour"], "start_hour")
                hours = number(item["hours"], "hours")
                if not hours or start < previous_start:
                    raise ValueError("时长须为正，段内起点须按非降序排列")
                previous_start = start
                end = start + hours
                delta = number(item["delta_c"], "delta_c", signed=True)
                tariff = number(item["tariff"], "tariff")
                currents = item["phase_a"]
                if not isinstance(currents, list) or len(currents) != 3:
                    raise ValueError("phase_a 需要三个相电流")
                squared = sum((number(i, "phase_a") ** 2 for i in currents), ZERO)
                resistance = ref * (D("1") + alpha * delta)
                identity = dict(segment_id=sid, interval_id=iid)
                if start < latest_end:
                    alerts.append(dict(**identity, level="CRITICAL", code="OVERLAP",
                                       message=f"与时段 {latest_id} 重叠"))
                if end > latest_end:
                    latest_end, latest_id = end, iid
                row = dict(**identity, start_hour=display(start), end_hour=display(end),
                           hours=display(hours), tariff=display(tariff),
                           r_ohm=display(resistance), power_w=None, energy_kwh=None, cost_yuan=None)
                rows.append(row)
                if ref < ZERO or resistance < ZERO:
                    alerts.append(dict(**identity, level="CRITICAL", code="NEGATIVE_RESISTANCE",
                                       message="参考电阻为负" if ref < ZERO else "修正电阻为负"))
                    continue
                power = squared * resistance
                energy = power * hours / D("1000")
                cost = energy * tariff
                energy_total += energy
                cost_total += cost
                row.update(power_w=display(power, "0.000001"),
                           energy_kwh=display(energy, "0.000001"), cost_yuan=display(cost, "0.01"))
        totals = None if alerts else dict(energy_kwh=display(energy_total, "0.000001"),
                                          cost_yuan=display(cost_total, "0.01"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, rows=rows,
                    totals=totals, alerts=alerts)


def build_demo_data():
    def slot(name, start, delta, price):
        return dict(interval_id=name, start_hour=start, hours=2, phase_a=[90, 100, 110],
                    delta_c=delta, tariff=price)

    return dict(segments=[
        dict(segment_id="S1", r_ref_ohm="0.05", alpha_per_c="0.00393",
             intervals=[slot("A", 0, 20, "0.6"), slot("B", 2, 25, "0.8")]),
        dict(segment_id="S2", r_ref_ohm="0.03", alpha_per_c="0.00393",
             intervals=[slot("C", 0, 10, "0.6"), slot("D", 1, 15, "0.8")]),
        dict(segment_id="S3", r_ref_ohm="-0.02", alpha_per_c="0.00393",
             intervals=[slot("E", 0, 10, "0.6")])])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"政策参数：{POLICY}", "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} "
                     f"`{alert['segment_id']}/{alert['interval_id']}` {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 分段明细", "",
                  "|线段|时段|起点 h|终点 h|时长 h|元/kWh|修正 Ω|铜损 W|电量 kWh|费用 元|",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in report["rows"]:
        lines.append("|" + "|".join("—" if v is None else v for v in row.values()) + "|")
    totals = report["totals"]
    lines += ["", "## 合计", "",
              f"铜损电量 {totals['energy_kwh']} kWh，电费 {totals['cost_yuan']} 元。"
              if totals else "存在冲突，暂停合计。请核对明细。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
