#!/usr/bin/env python3
"""企业自动化年度工时与三年投资审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from pathlib import Path

TITLE = "企业 RPA 与 AI 流程自动化 ROI、异常人工兜底损耗及 FTE 工时回本周期审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅供情景测算，不构成最终审计意见。释放工时折价不代表已实现现金节省。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
HOUR, YEAR, TERM = D("60"), D("12"), D("3")
DEFAULTS = {"exception_cap_pct": "10", "ui_change_cap_pct": "20", "discount_pct": "8"}
PARAMS = (
    "annual_volume", "manual_minutes", "exception_pct", "rework_minutes",
    "supervision_hours", "hourly_cost", "development", "integration",
    "annual_license", "api_per_run", "annual_maintenance", "ui_change_pct",
)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    limit = HUNDRED if key.endswith("_pct") else D("1000000000000")
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -6:
        raise ValueError(f"{key} 须在 0 至 {limit} 之间，最多六位小数")
    if key == "annual_volume" and n != n.to_integral_value():
        raise ValueError("annual_volume 必须为整数")
    if key in ("manual_minutes", "hourly_cost") and not n:
        raise ValueError(f"{key} 必须大于零")
    return n if n else ZERO


def fixed(n, unit="0.01"):
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def validate(data):
    if not isinstance(data, dict) or data.keys() - {"processes", *DEFAULTS}:
        raise ValueError("根对象字段无效")
    rows = data.get("processes")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("processes 须含 1 至 1000 项")
    policy = {k: number(data.get(k, v), k) for k, v in DEFAULTS.items()}
    processes = {}
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != {"id", *PARAMS}:
            raise ValueError(f"第 {index} 项字段缺失或多余")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key):
            raise ValueError(f"第 {index} 项流程编号无效")
        if key in processes:
            raise ValueError("流程编号重复")
        processes[key] = {k: number(row[k], k) for k in PARAMS}
    return policy, processes


def compare_scores_desc(left, right):
    """用正分母交叉相乘，精确同分时让排序键继续比较编号。"""
    left_num, left_den = left
    right_num, right_den = right
    return int((right_num * left_den).compare(left_num * right_den))


score_key = cmp_to_key(compare_scores_desc)


def audit(key, p, policy, peak):
    volume = p["annual_volume"]
    gross = volume * p["manual_minutes"]
    rework = volume * p["exception_pct"] / HUNDRED * p["rework_minutes"]
    net = gross - rework - HOUR * p["supervision_hours"]
    capex = p["development"] + p["integration"]
    api = volume * p["api_per_run"]
    opex = p["annual_license"] + api + p["annual_maintenance"]
    tco = capex + TERM * opex

    # 保留以 60 为公分母的金额分子，确保盈亏边界和回本期不受循环小数影响。
    benefit60 = net * p["hourly_cost"]
    cash60 = benefit60 - HOUR * opex
    savings60 = TERM * cash60 - HOUR * capex
    q = ONE + policy["discount_pct"] / HUNDRED
    cube = q * q * q
    npv = (cash60 * (q*q + q + ONE) - HOUR * capex * cube) / (HOUR * cube)
    roi = savings60 * HUNDRED / (HOUR * tco) if tco else None
    months = YEAR * HOUR * capex / cash60 if cash60 > ZERO else None

    stability = (HUNDRED - p["exception_pct"]) * (HUNDRED - p["ui_change_pct"]) / HUNDRED
    volume_num, volume_den = HUNDRED * volume, peak or ONE
    # 直接用 300C / (3C + K)；回本月数可能是循环小数，只用于展示。
    if cash60 > ZERO:
        speed_num = HUNDRED * TERM * cash60
        speed_den = TERM * cash60 + HOUR * capex
    else:
        speed_num, speed_den = ZERO, ONE
    # 等权平均先通分，仅在展示时作除法。
    score_num = (stability * volume_den + volume_num) * speed_den + speed_num * volume_den
    score_den = D("3") * volume_den * speed_den

    alerts = []

    def flag(level, code, message):
        alerts.append(dict(level=level, code=code, message=message, policy=POLICY))

    if p["exception_pct"] > policy["exception_cap_pct"]:
        flag("CRITICAL", "EXCEPTION_CAP", "异常率超过上限")
    if p["ui_change_pct"] > policy["ui_change_cap_pct"]:
        flag("WARNING", "BRITTLE_UI", "界面变更率超过上限，建议复核流程稳定性")
    if net < ZERO:
        flag("CRITICAL", "NEGATIVE_HOURS", "返工与监督耗时超过毛节省工时")
    if savings60 < ZERO:
        flag("CRITICAL", "NEGATIVE_SAVINGS", "三年净节省为负")

    result = dict(
        id=key, inputs={k: format(v, "f") for k, v in p.items()},
        gross_hours=fixed(gross / HOUR), rework_hours=fixed(rework / HOUR),
        net_hours=fixed(net / HOUR), annual_labor_value=fixed(benefit60 / HOUR),
        capex=fixed(capex), annual_api=fixed(api), annual_opex=fixed(opex),
        annual_net_cash=fixed(cash60 / HOUR), tco_3y=fixed(tco),
        net_savings_3y=fixed(savings60 / HOUR), npv_3y=fixed(npv),
        roi_pct=fixed(roi) if roi is not None else None,
        payback_months=fixed(months, "0.000001") if months is not None else None,
        stability_score=fixed(stability), volume_score=fixed(volume_num / volume_den),
        speed_score=fixed(speed_num / speed_den), score=fixed(score_num / score_den), alerts=alerts,
    )
    critical = any(a["level"] == "CRITICAL" for a in alerts)
    return (critical, score_key((score_num, score_den)), key), result


def calculate(data):
    with localcontext() as ctx:
        # 忽略整数业务量的小数尾零，分子至多 86 位、分母至多 70 位。
        # 即使各保留两处业务量的六位尾零，交叉乘积也不超过 180 位。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        policy, processes = validate(data)
        peak = max(p["annual_volume"] for p in processes.values())
        ranked = sorted(audit(k, p, policy, peak) for k, p in processes.items())
        results = []
        for rank, (_, row) in enumerate(ranked, 1):
            results.append(dict(rank=rank, **row))
        return dict(policy=POLICY, disclaimer=NOTICE,
                    parameters={k: format(v, "f") for k, v in policy.items()},
                    processes=results)


def render_markdown(report):
    policy = report["parameters"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"阈值和评分规则均为{POLICY}。异常率上限 {policy['exception_cap_pct']}%，"
             f"界面变更率上限 {policy['ui_change_cap_pct']}%，年折现率 {policy['discount_pct']}%。",
             "", "## 流程优先级与三年收益（元）", "",
             "|排名|流程|稳定性|业务量分|回本分|总分|三年 TCO|净节省|ROI (%)|NPV|回本月数|",
             "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["processes"]:
        lines.append(f"|{r['rank']}|{r['id']}|{r['stability_score']}|{r['volume_score']}|"
                     f"{r['speed_score']}|{r['score']}|{r['tco_3y']}|{r['net_savings_3y']}|"
                     f"{r['roi_pct'] or '无成本'}|{r['npv_3y']}|{r['payback_months'] or '无法回本'}|")
    lines.extend(["", "## 年度工时、成本与风险"])
    for r in report["processes"]:
        p = r["inputs"]
        lines.extend(["", f"### {r['id']}", "",
                      f"年运行 {p['annual_volume']} 次，异常率 {p['exception_pct']}%，"
                      f"界面变更率 {p['ui_change_pct']}%。毛节省 {r['gross_hours']} 小时，"
                      f"返工 {r['rework_hours']} 小时，监督维护 {p['supervision_hours']} 小时，"
                      f"净释放 {r['net_hours']} 小时，折价 {r['annual_labor_value']} 元。",
                      "", f"初始投入 {r['capex']} 元，年运营成本 {r['annual_opex']} 元"
                      f"（含接口费 {r['annual_api']} 元），年净现金流 {r['annual_net_cash']} 元。", ""])
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
        if not r["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    base = dict(annual_volume=12000, manual_minutes=5, rework_minutes=15,
                supervision_hours=40, hourly_cost=80, development=30000,
                integration=6000, annual_license=8000, api_per_run="0.25",
                annual_maintenance=3000)
    return dict(processes=[
        dict(base, id="A", exception_pct=2, ui_change_pct=5),
        dict(base, id="B", exception_pct=8, ui_change_pct=30),
        dict(base, id="C", exception_pct=40, ui_change_pct=10),
    ])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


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
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["processes"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
