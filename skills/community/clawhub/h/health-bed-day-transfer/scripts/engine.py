#!/usr/bin/env python3
"""住院跨科床日归属核算。"""
import argparse
import json
import re
import sys
from bisect import bisect_left
from datetime import datetime
from decimal import Decimal, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "住院跨科床日归属核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不作为最终审计或结算依据。"
ZERO = Decimal("0")
ONE = Decimal("1")
CENT = Decimal("0.01")


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def plain_token(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return Decimal(token)


def load_json(raw):
    return json.loads(raw, parse_float=plain_token, parse_int=plain_token,
                      parse_constant=plain_token, object_pairs_hook=unique_object)


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def rows(data, key, allow_empty=False):
    value = data[key]
    if not isinstance(value, list) or (not allow_empty and not value):
        raise ValueError(f"{key} 数组无效或缺少必要记录")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("标识仅限非空 ASCII 字母、数字、下划线和短横线")
    return value


def instant(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", value):
        raise ValueError("时点格式须为 YYYY-MM-DDTHH:MM:SS")
    datetime.fromisoformat(value)
    return value  # 固定宽度、同一时区，字典序即时间序。


def rate(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("日费率须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("日费率格式无效")
    number = Decimal(value)
    if not number.is_finite() or number < ZERO:
        raise ValueError("日费率须为非负有限数")
    return number or ZERO


def sorted_stays(record, rates, admission, discharge):
    stays = []
    for row in rows(record, "stays", allow_empty=True):
        fields(row, "ward_id start end")
        ward = identifier(row["ward_id"])
        if ward not in rates:
            raise ValueError("科室缺少日费率")
        start, end = instant(row["start"]), instant(row["end"])
        if not admission <= start < end <= discharge:
            raise ValueError("停留区间为空、倒置或超出住院范围")
        stays.append((start, end, ward))
    stays.sort()
    for previous, current in zip(stays, stays[1:]):
        if current[0] < previous[1]:
            raise ValueError("同次住院的停留区间重叠")
    return stays


def calculate(data):
    fields(data, "ward_rates census_instants encounters")
    rates = {}
    for row in rows(data, "ward_rates"):
        fields(row, "ward_id day_rate")
        ward = identifier(row["ward_id"])
        if ward in rates:
            raise ValueError("科室费率标识重复")
        rates[ward] = rate(row["day_rate"])

    times = sorted(instant(t) for t in rows(data, "census_instants"))
    if len(set(times)) != len(times):
        raise ValueError("盘点时点重复")
    records = {}
    for record in rows(data, "encounters"):
        fields(record, "encounter_id admission discharge stays")
        key = identifier(record["encounter_id"])
        if key in records:
            raise ValueError("住院标识重复")
        begin, end = instant(record["admission"]), instant(record["discharge"])
        if begin >= end:
            raise ValueError("住院区间为空或倒置")
        records[key] = (begin, end, sorted_stays(record, rates, begin, end))

    with localcontext() as ctx:
        # 普通十进制输入的整数位数不超过系数位数。乘积、汇总及进位也需指数空间。
        ctx.prec = max(len(v.as_tuple().digits) for v in rates.values()) + 50
        ctx.Emax = max(ctx.Emax, ctx.prec)
        ctx.Emin = min(ctx.Emin, min(v.adjusted() for v in rates.values()))
        ctx.rounding = ROUND_HALF_UP
        counts = dict.fromkeys(rates, ZERO)
        assigned, uncovered, alerts = [], [], []
        for key, (begin, end, stays) in sorted(records.items()):
            left, right = bisect_left(times, begin), bisect_left(times, end)
            if left == right:
                alerts.append(dict(level="WARNING", code="NO_CENSUS", encounter_id=key))
            index = 0
            for t in times[left:right]:
                while index < len(stays) and stays[index][1] <= t:
                    index += 1
                if index < len(stays) and stays[index][0] <= t:
                    ward = stays[index][2]
                    counts[ward] += ONE
                    assigned.append(dict(encounter_id=key, instant=t, ward_id=ward))
                else:
                    uncovered.append(dict(encounter_id=key, instant=t))
                    alerts.append(dict(level="CRITICAL", code="UNCOVERED",
                                       encounter_id=key, instant=t))

        wards = []
        total = ZERO
        for ward, value in sorted(rates.items()):
            days = counts[ward]
            charge = (days * value).quantize(CENT, rounding=ROUND_HALF_UP)
            total += charge
            wards.append(dict(ward_id=ward, day_rate=format(value, "f"),
                              days=int(days), charge=format(charge, "f")))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, assignments=assigned,
                    uncovered=uncovered, wards=wards, total_days=int(sum(counts.values(), ZERO)),
                    total_charge=format(total, ".2f"), alerts=alerts)


def build_demo_data():
    return {
        "ward_rates": [{"ward_id": "W-A", "day_rate": "65.50"},
                       {"ward_id": "W-B", "day_rate": "80.005"}],
        "census_instants": [f"2026-04-0{d}T00:00:00" for d in "234"],
        "encounters": [
            dict(encounter_id="E-A", admission="2026-04-01T15:00:00",
                 discharge="2026-04-04T10:00:00", stays=[
                     dict(ward_id="W-B", start="2026-04-03T00:00:00", end="2026-04-03T23:00:00"),
                     dict(ward_id="W-A", start="2026-04-01T15:00:00", end="2026-04-03T00:00:00")]),
            dict(encounter_id="E-B", admission="2026-04-02T09:00:00",
                 discharge="2026-04-02T18:00:00", stays=[
                     dict(ward_id="W-A", start="2026-04-02T09:00:00", end="2026-04-02T18:00:00")])
        ]
    }


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 科室汇总", "",
             "|科室|日费率（元）|床日|费用（元）|", "|---|---:|---:|---:|"]
    for row in report["wards"]:
        lines.append("|`{ward_id}`|{day_rate}|{days}|{charge}|".format(**row))
    lines += ["", "已归属合计 {total_days} 床日，{total_charge} 元。".format(**report),
              "", "## 盘点归属", "", "|住院标识|盘点时点|科室|", "|---|---|---|"]
    lines.extend("|`{encounter_id}`|{instant}|`{ward_id}`|".format(**row)
                 for row in report["assignments"])
    lines += ["", "## 未覆盖时点与预警", ""]
    for alert in report["alerts"]:
        detail = (alert["instant"] + " 无科室覆盖，未计费"
                  if "instant" in alert else "住院期间无盘点时点")
        lines.append(f"- **{alert['level']}** {alert['code']} `{alert['encounter_id']}` {detail}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["uncovered"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
