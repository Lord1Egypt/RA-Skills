#!/usr/bin/env python3
"""大型医疗设备临床工程辅助审计。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医院大型医疗设备预防性维护（PM）准时率、MTBF/可用率 SLA 与折旧报废更新决策审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供临床工程质量管理辅助参考，不构成监管认证、最终审计或报废批准。"
ZERO, HUNDRED = D("0"), D("100")
TASKS = {"pm": "预防性维护", "calibration": "校准"}
DEFAULTS = {"uptime_target_pct": "98", "replace_threshold_pct": "50"}
HOURS = "scheduled_hours operating_hours downtime_hours repair_hours"
COSTS = "acquisition_cost annual_repair_cost cumulative_repair_cost replacement_cost credit_per_hour"
REQUIRED = "id risk electrical pm calibration failure_count " + HOURS + " " + COSTS


class ValueConflict(ValueError):
    """各字段值合法，但相互矛盾。"""


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required.split()) <= obj.keys() <= set(required.split()).union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def numeric(value, key, places=6):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    if not n.is_finite() or not ZERO <= n < D("1E15") or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    # JSON 解析后还要按字段校验小数位。零也必须保留原始精度。
    return n if n else n.copy_abs()


def fixed(n, unit="0.000001"):
    if n is None:
        return None
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def task_status(task, cutoff):
    fields(task, "due completed")
    due = day(task["due"])
    if task["completed"] is None:
        return "OVERDUE" if due < cutoff else "DUE_TODAY" if due == cutoff else "UPCOMING"
    done = day(task["completed"])
    if done > cutoff:
        raise ValueConflict("完成日期晚于审计日")
    return "LATE" if done > due else "ON_TIME"


def audit_device(row, cutoff, alerts):
    fields(row, REQUIRED, DEFAULTS)
    ident, risk = row["id"], row["risk"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", ident):
        raise ValueError("设备编号无效")
    if risk not in ("HIGH", "MEDIUM", "LOW") or row["electrical"] not in ("PASS", "FAIL"):
        raise ValueError("风险等级或电气安全结果无效")

    def alert(code, message, critical=False):
        alerts.append(dict(id=ident, level="CRITICAL" if critical else "WARN",
                           code=code, message=message))

    result = dict(id=ident, risk=risk, electrical=row["electrical"])
    for key, label in TASKS.items():
        task = row[key]
        status = task_status(task, cutoff)
        result[key] = dict(task, status=status)
        if status == "OVERDUE":
            alert(key.upper() + "_OVERDUE", label + "逾期未完成", risk == "HIGH")
        elif status == "LATE":
            alert(key.upper() + "_LATE", label + "逾期后补做")
    if row["electrical"] == "FAIL":
        alert("ELECTRICAL_FAIL", "电气安全检查未通过", True)

    scheduled, operating, down, repair = (numeric(row[k], k) for k in HOURS.split())
    count = numeric(row["failure_count"], "failure_count", 0)
    if not scheduled:
        raise ValueError("排班小时须为正")
    price, annual, cumulative, replacement, rate = (numeric(row[k], k, 2) for k in COSTS.split())
    if not price or not replacement:
        raise ValueError("原值、重置价须为正")
    target, threshold = (numeric(row.get(k, v), k) for k, v in DEFAULTS.items())
    if not ZERO < target <= HUNDRED or not ZERO < threshold <= HUNDRED:
        raise ValueError("政策百分数须大于 0 且不超过 100")
    if operating + down > scheduled:
        raise ValueConflict("运行与停机小时之和超过排班小时")
    if repair > down:
        raise ValueConflict("维修小时超过停机小时")
    if not count and repair:
        raise ValueConflict("故障次数为零但维修小时大于零")
    if annual > cumulative:
        raise ValueConflict("年度维修费超过累计维修费")

    allowed = scheduled * (HUNDRED - target) / HUNDRED
    excess = max(ZERO, down - allowed)
    if excess:
        alert("UPTIME_BREACH", "可用率低于约定值，核对抵扣")
    if cumulative * HUNDRED > replacement * threshold:
        alert("REPLACE_REVIEW", "累计维修占比超限，建议复核更新方案")
    result.update(
        uptime_target_pct=fixed(target), replace_threshold_pct=fixed(threshold),
        credit_per_hour=fixed(rate, "0.01"),
        mtbf_hours=fixed(operating / count if count else None),
        mttr_hours=fixed(repair / count if count else None),
        uptime_pct=fixed((scheduled - down) * HUNDRED / scheduled),
        excess_hours=fixed(excess, "0.00000000000001"),
        credit=fixed(excess * rate, "0.01"),
        service_cost_pct=fixed(annual * HUNDRED / price),
        repair_to_replacement_pct=fixed(cumulative * HUNDRED / replacement))
    return result


def calculate(data):
    fields(data, "as_of devices")
    cutoff = day(data["as_of"])
    if not isinstance(data["devices"], list) or not 1 <= len(data["devices"]) <= 10000:
        raise ValueError("devices 需要 1 至 10000 条记录")
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 64, ROUND_HALF_UP
        alerts, devices, seen = [], [], set()
        for index, row in enumerate(data["devices"], 1):
            try:
                item = audit_device(row, cutoff, alerts)
                if item["id"] in seen:
                    raise ValueError("设备编号重复")
            except ValueError as exc:
                raise type(exc)(f"第 {index} 台设备，{exc}") from exc
            seen.add(item["id"])
            devices.append(item)
        rates = {}
        for key in TASKS:
            due = [item[key] for item in devices if item[key]["due"] <= data["as_of"]]
            total = D(len(due))
            timely = sum((D(1) for task in due if task["status"] == "ON_TIME"), ZERO)
            rates[key] = dict(due=str(total), on_time=str(timely),
                              on_time_pct=fixed(timely * HUNDRED / total if total else None))
        return dict(policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"], rates=rates,
                    total_credit=fixed(sum((D(d["credit"]) for d in devices), ZERO), "0.01"),
                    devices=devices, alerts=alerts)


def build_demo_data():
    base = dict(id="CT-A", risk="MEDIUM", electrical="PASS",
                pm=dict(due="2026-06-25", completed="2026-06-23"),
                calibration=dict(due="2026-06-30", completed="2026-06-30"),
                scheduled_hours=500, operating_hours=450, downtime_hours=10,
                repair_hours=6, failure_count=2, credit_per_hour=120,
                acquisition_cost=800000, annual_repair_cost=42000,
                cumulative_repair_cost=150000, replacement_cost=600000)
    return dict(as_of="2026-06-30", devices=[
        base, dict(base, id="VENT-B", risk="HIGH", electrical="FAIL",
                   pm=dict(due="2026-06-29", completed=None), downtime_hours=25,
                   acquisition_cost=120000, annual_repair_cost=15000,
                   cumulative_repair_cost=55000, replacement_cost=100000)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"审计日 {report['as_of']}，政策参数均为{POLICY}。",
             "", "## 到期任务准时率", ""]
    for key, label in TASKS.items():
        r = report["rates"][key]
        pct = r["on_time_pct"] + "%" if r["on_time_pct"] else "无到期任务"
        lines.append(f"- {label} {r['on_time']}/{r['due']}（{pct}）")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['id']}` {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", f"## 设备明细（合计抵扣 {report['total_credit']} 元）"]
    for d in report["devices"]:
        lines += ["", f"### `{d['id']}`（{d['risk']}）", "", f"- 电气安全 {d['electrical']}"]
        for key, label in TASKS.items():
            t = d[key]
            lines.append(f"- {label} 应于 {t['due']} 完成，实际 {t['completed'] or '未完成'}，{t['status']}")
        lines += [f"- MTBF / MTTR（小时） {d['mtbf_hours'] or '无故障'} / {d['mttr_hours'] or '无故障'}",
                  f"- 可用率 {d['uptime_pct']}%，目标 {d['uptime_target_pct']}%，超停 {d['excess_hours']} 小时，"
                  f"每小时 {d['credit_per_hour']} 元，抵扣 {d['credit']} 元",
                  f"- 年维修费占原值 {d['service_cost_pct']}%，累计维修费占重置价 "
                  f"{d['repair_to_replacement_pct']}%，更新复核线 {d['replace_threshold_pct']}%"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if len(token) > 23 or "e" in token.lower():
        raise ValueError("请使用普通十进制数")
    return numeric(token, "JSON")


def load_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_int=parse_number,
                      parse_float=parse_number, parse_constant=parse_number)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或字段值冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except ValueConflict as exc:
        print(f"[ERROR] 字段值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
