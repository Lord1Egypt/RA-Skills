#!/usr/bin/env python3
"""压缩空气泄漏与变频节电测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "压缩空气泄漏与变频节电测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须由专业人员复核，不构成最终审计结论。"
ZERO = D("0")
MAXIMUM = D("1000000000000000")
YEAR = D("8784")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:[.][0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式错误，限16位整数和6位小数")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= MAXIMUM or not -6 <= n.as_tuple().exponent <= 0:
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    return number(raw, "JSON 数值")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def records(rows, minimum, key):
    if not isinstance(rows, list) or not minimum <= len(rows) <= 1000:
        raise ValueError(f"{key} 须有 {minimum} 至 1000 条记录")
    return rows


def curve(rows, key):
    points = []
    for row in records(rows, 2, key):
        fields(row, "flow_m3h power_kw")
        flow = number(row["flow_m3h"], "flow_m3h")
        power = number(row["power_kw"], "power_kw")
        if flow and not power:
            raise ValueError("正流量的功率必须为正")
        if points and (flow <= points[-1][0] or power < points[-1][1]):
            raise ValueError(f"{key} 流量须严格递增，功率不得下降")
        points.append((flow, power))
    return points


def interpolate(points, flow):
    if not points[0][0] <= flow <= points[-1][0]:
        return None
    x, y = points[0]
    for right, power in points[1:]:
        if flow <= right:
            value = y + (flow - x) * (power - y) / (right - x)
            return value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
        x, y = right, power


def display(n, unit=None):
    if unit:
        n = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(n.normalize(), "f") if n else "0"


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return review(data)


def review(data):
    fields(data, "fixed_curve vfd_curve periods tariff_yuan_kwh annual_cost_yuan")
    fixed = curve(data["fixed_curve"], "fixed_curve")
    vfd = curve(data["vfd_curve"], "vfd_curve")
    price = number(data["tariff_yuan_kwh"], "tariff_yuan_kwh")
    cost = number(data["annual_cost_yuan"], "annual_cost_yuan")
    alerts, details = [], []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  tariff_yuan_kwh=display(price), annual_cost_yuan=display(cost),
                  periods=details, totals=None, alerts=alerts)

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    seen = set()
    hours = leakage = residual = repair = incremental = ZERO
    for row in records(data["periods"], 1, "periods"):
        fields(row, "id unloaded_hours measured_m3h residual_m3h")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", key):
            raise ValueError("时段 ID 格式无效")
        if key in seen:
            raise ValueError("时段 ID 重复")
        seen.add(key)
        h = number(row["unloaded_hours"], "unloaded_hours")
        before = number(row["measured_m3h"], "measured_m3h")
        after = number(row["residual_m3h"], "residual_m3h")
        hours += h
        if not h or hours > YEAR or after > before:
            raise ValueError("时数须为正且合计不超过8784，剩余泄漏不得超过实测")
        detail = dict(id=key, unloaded_hours=display(h), measured_m3h=display(before),
                      residual_m3h=display(after), leakage_m3=display(before * h),
                      residual_m3=display(after * h), estimate=None)
        details.append(detail)
        base = interpolate(fixed, before)
        repaired = interpolate(fixed, after)
        converted = interpolate(vfd, after)
        missing = [label for label, value in (("修复前原机", base), ("修复后原机", repaired),
                                               ("修复后变频", converted)) if value is None]
        if missing:
            alert("CRITICAL", "CURVE_CONFLICT", f"{key} {'、'.join(missing)}流量超出曲线范围")
            continue
        saved = (base - repaired) * h
        extra = (repaired - converted) * h
        detail["estimate"] = dict(before_kw=display(base), repaired_kw=display(repaired),
                                  vfd_kw=display(converted), repair_kwh=display(saved),
                                  vfd_increment_kwh=display(extra))
        leakage += before * h
        residual += after * h
        repair += saved
        incremental += extra
        if extra < ZERO:
            alert("WARNING", "VFD_PENALTY", f"{key} 变频后耗电增加，已计入负节电量")
    if any(a["code"] == "CURVE_CONFLICT" for a in alerts):
        return report
    total = repair + incremental
    gross = total * price
    net = gross - cost
    report["totals"] = dict(unloaded_hours=display(hours), leakage_m3=display(leakage),
                            residual_m3=display(residual), repair_kwh=display(repair),
                            vfd_increment_kwh=display(incremental), saved_kwh=display(total),
                            gross_yuan=display(gross, "0.01"), net_yuan=display(net, "0.01"))
    if net < ZERO:
        alert("CRITICAL", "NET_LOSS", "舍入前年净收益为负")
    elif not net:
        alert("WARNING", "BREAK_EVEN", "年净收益为零")
    return report


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"规则与阈值均为{POLICY}。{NOTICE}", "",
             f"电价 {r['tariff_yuan_kwh']} 元/kWh，年增量成本 {r['annual_cost_yuan']} 元。",
             "", "## 年度测算", ""]
    t = r["totals"]
    if t:
        lines += [f"卸载 {t['unloaded_hours']} h，泄漏量由 {t['leakage_m3']} 降至 {t['residual_m3']} m³。",
                  f"修复节电 {t['repair_kwh']} kWh，变频增量 {t['vfd_increment_kwh']} kWh，合计 {t['saved_kwh']} kWh。",
                  f"节省电费 {t['gross_yuan']} 元，**年净收益 {t['net_yuan']} 元**。"]
    else:
        lines.append("曲线覆盖冲突，暂停年度汇总。")
    lines += ["", "## 时段明细", "", "功率依次为修复前原机、修复后原机、修复后变频。", "",
              "|时段|卸载 h|泄漏前后 m³|三阶段 kW|修复 kWh|变频增量 kWh|",
              "|---|---:|---:|---:|---:|---:|"]
    for row in r["periods"]:
        e = row["estimate"]
        tail = (f"{e['before_kw']} / {e['repaired_kw']} / {e['vfd_kw']}|"
                f"{e['repair_kwh']}|{e['vfd_increment_kwh']}" if e else "冲突|—|—")
        lines.append(f"|{row['id']}|{row['unloaded_hours']}|{row['leakage_m3']} → {row['residual_m3']}|{tail}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(fixed_curve=[dict(flow_m3h=0, power_kw=6), dict(flow_m3h=120, power_kw=18)],
                vfd_curve=[dict(flow_m3h=0, power_kw=3), dict(flow_m3h=120, power_kw=21)],
                periods=[dict(id="夜间", unloaded_hours=1200, measured_m3h=80, residual_m3h=20),
                         dict(id="周末", unloaded_hours=300, measured_m3h=100, residual_m3h=80)],
                tariff_yuan_kwh="0.8", annual_cost_yuan=8500)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
