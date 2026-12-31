#!/usr/bin/env python3
"""无功电量超额电费核算。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "无功电量超额电费核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
ENERGY = ("active_kwh", "import_kvarh", "export_kvarh")
CHARGES = ("expected_charge", "billed_charge", "difference")


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{field} 数值无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{field} 限普通十进制，整数最多 36 位，小数最多 18 位")
    amount = Decimal(token)
    if amount < ZERO:
        raise ValueError(f"{field} 不得为负")
    return amount or ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, *keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象必须且仅包含 " + ", ".join(keys))


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("标识符限 1 至 64 个字母、汉字、数字、下划线、点或短横线")
    return value


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", value):
        raise ValueError("时间格式须为 YYYY-MM-DDTHH:MM:SS")
    return datetime.fromisoformat(value)


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate(data):
    # Three factors of up to 54 digits each, plus headroom for summation.
    with localcontext() as ctx:
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "bands", "intervals")
    for key in ("bands", "intervals"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 必须是非空数组")

    groups = {}
    for item in data["bands"]:
        fields(item, "band", "allowed_tangent", "tariff", "billed_charge")
        band = identifier(item["band"])
        if band in groups:
            raise ValueError("计费时段重复")
        groups[band] = dict(band=band, interval_count=0, **dict.fromkeys(ENERGY, ZERO))
        for key in ("allowed_tangent", "tariff", "billed_charge"):
            groups[band][key] = number(item[key], key)

    seen = set()
    previous_end = None
    for item in data["intervals"]:
        fields(item, "id", "band", "start", "end", *ENERGY)
        uid = identifier(item["id"])
        if uid in seen:
            raise ValueError("读数 ID 重复")
        seen.add(uid)
        start, end = timestamp(item["start"]), timestamp(item["end"])
        if start >= end or (previous_end is not None and start < previous_end):
            raise ValueError("区间为空、逆序、重复或重叠")
        previous_end = end
        group = groups.get(identifier(item["band"]))
        if group is None:
            raise ValueError("读数引用未定义的计费时段")
        group["interval_count"] += 1
        for key in ENERGY:
            group[key] += number(item[key], key)

    totals = dict.fromkeys(CHARGES, ZERO)
    rows, alerts = [], []
    for band, group in groups.items():
        if not group["interval_count"]:
            raise ValueError("计费时段缺少读数")
        allowance = group["active_kwh"] * group["allowed_tangent"]
        excess = max(ZERO, group["import_kvarh"] - allowance)
        expected = money(excess * group["tariff"])
        billed = money(group["billed_charge"])
        difference = billed - expected
        group.update(allowance_kvarh=allowance, excess_kvarh=excess,
                     expected_charge=expected, billed_charge=billed, difference=difference)
        for key in CHARGES:
            totals[key] += group[key]
        if difference:
            alerts.append(dict(level="CRITICAL", code="CHARGE_MISMATCH", band=band))
        elif excess:
            alerts.append(dict(level="WARNING", code="EXCESS", band=band))
        for key, value in group.items():
            if isinstance(value, Decimal):
                group[key] = str(value) if key in CHARGES else plain(value)
        rows.append(group)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, bands=rows,
                totals={k: str(v) for k, v in totals.items()}, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"允许正切值和单价均为{POLICY}。反送无功不抵扣。",
             "", "## 电量核算", "", "有功单位为 kWh，无功单位为 kvarh。",
             "", "|时段|区间数|有功|输入无功|反送无功|允许正切值|免费额度|超额|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["bands"]:
        lines.append("|{band}|{interval_count}|{active_kwh}|{import_kvarh}|{export_kvarh}|"
                     "{allowed_tangent}|{allowance_kvarh}|{excess_kvarh}|".format(**row))
    lines += ["", "## 电费对账（元）", "", "|时段|单价（元/kvarh）|应计|账单|账单减应计|",
              "|---|---:|---:|---:|---:|"]
    for row in report["bands"]:
        lines.append("|{band}|{tariff}|{expected_charge}|{billed_charge}|{difference}|".format(**row))
    lines += ["|合计||{expected_charge}|{billed_charge}|{difference}|".format(**report["totals"]),
              "", "## 核对提示", ""]
    for alert in report["alerts"]:
        reason = "账单金额不符" if alert["level"] == "CRITICAL" else "无功超额，金额相符"
        lines.append(f"- **{alert['level']}** {alert['band']}　{reason}")
    return "\n".join(lines if report["alerts"] else lines + ["无预警。"])


def demo():
    return {
        "bands": [dict(band="谷", allowed_tangent="0.4", tariff="0.12", billed_charge=0),
                  dict(band="峰", allowed_tangent="0.3", tariff="0.25", billed_charge=8),
                  dict(band="平", allowed_tangent="0.4", tariff="0.16", billed_charge="1.60")],
        "intervals": [
            dict(id=f"I{i}", band=band, start=f"2026-01-01T{i:02d}:00:00",
                 end=f"2026-01-01T{i+1:02d}:00:00", active_kwh=100,
                 import_kvarh=imported, export_kvarh=exported)
            for i, (band, imported, exported) in enumerate(
                [("谷", 25, 0), ("峰", 20, 0), ("峰", 60, 25), ("平", 50, 0)], 6)
        ],
    }


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="对账冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
