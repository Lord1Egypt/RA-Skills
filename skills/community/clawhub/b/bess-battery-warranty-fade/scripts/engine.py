#!/usr/bin/env python3
"""储能电池年度质保与补容核算。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "储能电站（BESS）电池容量衰减（SOH）、循环寿命质保违约判定与补容索赔核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计、失保或赔付认定。违约金为未扣除免责影响的估算。"
ZERO = D("0")
HUNDRED = D("100")
MAXIMUM = D("999999999999.999999")
LIMITS = ("min_rte_pct", "max_annual_efc", "max_c_rate", "max_hot_hours",
          "min_rest_soc_pct", "max_rest_soc_pct", "ld_usd_per_kwh", "rack_kwh")
READINGS = ("year", "nameplate_mwh", "usable_mwh", "annual_discharge_mwh",
            "lifetime_discharge_mwh", "rte_pct", "avg_c_rate", "hot_hours",
            "rest_soc_min_pct", "rest_soc_max_pct")


class DischargeConflict(ValueError):
    """年度与累计放电量分别合法，但彼此矛盾。"""


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("字段应严格包含 " + ", ".join(keys))


def number(obj, key):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 十进制格式错误")
    n = D(value)
    upper = HUNDRED if key.endswith("_pct") else MAXIMUM
    if key in ("hot_hours", "max_hot_hours"):
        upper = D("8784")
    if not n.is_finite() or not ZERO <= n <= upper or n.as_tuple().exponent < -6:
        raise ValueError(f"{key} 超出范围或精度")
    if key in ("year", "through_year") and (n < 1 or n != n.to_integral_value()):
        raise ValueError(f"{key} 必须为正整数")
    if not n and key in ("nameplate_mwh", "rack_kwh", "through_efc"):
        raise ValueError(f"{key} 必须大于零")
    return n if n else ZERO


def parse_curve(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("curve 必须为非空数组")
    keys = ("through_year", "through_efc", "soh_pct")
    curve = []
    year, cycles, soh = ZERO, ZERO, HUNDRED
    for row in rows:
        fields(row, keys)
        y, c, s = (number(row, k) for k in keys)
        if y <= year or c <= cycles or s > soh:
            raise ValueError("曲线年限与循环数须严格递增，SOH 不得上升")
        year, cycles, soh = y, c, s
        curve.append(dict(zip(keys, (y, c, s))))
    return curve


def ratio(n, d):
    return (n / d).quantize(D("0.000001"), rounding=ROUND_HALF_UP)


def audit(row, curve, limits):
    fields(row, ("id", *READINGS))
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key):
        raise ValueError("id 格式错误")
    t = {k: number(row, k) for k in READINGS}
    base, actual = t["nameplate_mwh"], t["usable_mwh"]
    annual, total = t["annual_discharge_mwh"], t["lifetime_discharge_mwh"]
    if actual > base or t["rest_soc_min_pct"] > t["rest_soc_max_pct"]:
        raise ValueError("可用容量或静置 SOC 范围无效")
    if annual > total or (t["year"] == 1 and annual != total):
        raise DischargeConflict("年度与累计放电量冲突")

    # 用能量交叉比较，避免展示精度改变选档或越限结果。
    band = next((b for b in curve if t["year"] <= b["through_year"]
                 and total <= base * b["through_efc"]), None)
    alerts = []

    def flag(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    target = gap = payout = racks = None
    if band is None:
        flag("CRITICAL", "OUTSIDE_CURVE", "超出年限或循环质保范围，暂停容量索赔测算")
    else:
        target = base * band["soh_pct"] / HUNDRED
        gap = max(ZERO, target - actual) * D("1000")
        payout = (gap * limits["ld_usd_per_kwh"]).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        racks, remainder = divmod(gap, limits["rack_kwh"])
        if remainder:
            racks += D("1")
        if gap:
            flag("CRITICAL", "SOH_SHORTFALL", "容量低于保证值，触发索赔复核")
    if t["rte_pct"] < limits["min_rte_pct"]:
        flag("CRITICAL", "RTE_SHORTFALL", "往返效率低于下限")
    if annual > base * limits["max_annual_efc"]:
        flag("CRITICAL", "ANNUAL_EFC", "年度等效满循环超限，存在失保风险")
    if t["avg_c_rate"] > limits["max_c_rate"]:
        flag("WARN", "C_RATE", "平均倍率超限，复核免责条件")
    if t["hot_hours"] > limits["max_hot_hours"]:
        flag("CRITICAL", "HOT_HOURS", "高于 35°C 的停留时长超限，存在失保风险")
    if t["rest_soc_min_pct"] < limits["min_rest_soc_pct"]:
        flag("WARN", "SOC_LOW", "静置 SOC 低于下限，复核免责条件")
    if t["rest_soc_max_pct"] > limits["max_rest_soc_pct"]:
        flag("WARN", "SOC_HIGH", "静置 SOC 高于上限，复核免责条件")
    return dict(id=key, readings=t, band=band, annual_efc=ratio(annual, base),
                lifetime_efc=ratio(total, base), soh_actual_pct=ratio(actual * HUNDRED, base),
                warranted_mwh=target, shortfall_kwh=gap, ld_usd=payout,
                augmentation_racks=racks, alerts=alerts)


def calculate(data):
    with localcontext(Context(prec=80, rounding=ROUND_HALF_UP)):
        fields(data, ("curve", "limits", "tests"))
        curve = parse_curve(data["curve"])
        fields(data["limits"], LIMITS)
        limits = {k: number(data["limits"], k) for k in LIMITS}
        if limits["min_rest_soc_pct"] > limits["max_rest_soc_pct"]:
            raise ValueError("静置 SOC 政策范围倒置")
        if not isinstance(data["tests"], list) or not data["tests"]:
            raise ValueError("tests 必须为非空数组")
        results = [audit(row, curve, limits) for row in data["tests"]]
        if len({r["id"] for r in results}) != len(results):
            raise ValueError("测试 id 重复")
        levels = {a["level"] for r in results for a in r["alerts"]}
        status = "CRITICAL" if "CRITICAL" in levels else "WARN" if levels else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    limits=limits, curve=curve, results=results)


def build_demo_data():
    clean = dict(id="A", year=5, nameplate_mwh=10, usable_mwh=9,
                 annual_discharge_mwh=4000, lifetime_discharge_mwh=20000,
                 rte_pct=90, avg_c_rate="0.4", hot_hours=50,
                 rest_soc_min_pct=20, rest_soc_max_pct=80)
    return dict(curve=[dict(through_year=5, through_efc=3000, soh_pct=90),
                       dict(through_year=10, through_efc=6000, soh_pct=80)],
                limits=dict(zip(LIMITS, (85, 600, "0.5", 100, 15, 85, 120, 200))),
                tests=[clean, dict(clean, id="B", year=10, usable_mwh="7.55",
                                   lifetime_discharge_mwh=60000, annual_discharge_mwh=6100,
                                   rte_pct=84, avg_c_rate="0.6", hot_hours=101,
                                   rest_soc_max_pct=90)])


def fixed(n):
    return format(n, "f")


def render_markdown(report):
    p = report["limits"]
    lines = [f"# {TITLE}", "", f"结论 **{report['status']}**。全部规则与参数均为 {POLICY}。",
             "", NOTICE, "", "## 运行与赔付参数", "",
             f"RTE ≥ {p['min_rte_pct']:f}%，年 EFC ≤ {p['max_annual_efc']:f}，"
             f"平均倍率 ≤ {p['max_c_rate']:f} C，高于 35°C ≤ {p['max_hot_hours']:f} 小时，"
             f"静置 SOC {p['min_rest_soc_pct']:f}% 至 {p['max_rest_soc_pct']:f}%。",
             f"单价 {p['ld_usd_per_kwh']:f} 美元/kWh，每架可用 {p['rack_kwh']:f} kWh。"]
    for r in report["results"]:
        t, b = r["readings"], r["band"]
        lines += ["", f"## {r['id']} · 第 {t['year']:f} 年", "",
                  "|实测/铭牌 MWh|SOH %|RTE %|年度/累计 EFC|平均 C|高温小时|静置 SOC %|",
                  "|---|---|---|---|---|---|---|",
                  f"|{t['usable_mwh']:f}/{t['nameplate_mwh']:f}|{r['soh_actual_pct']:f}|"
                  f"{t['rte_pct']:f}|{r['annual_efc']:f}/{r['lifetime_efc']:f}|"
                  f"{t['avg_c_rate']:f}|{t['hot_hours']:f}|"
                  f"{t['rest_soc_min_pct']:f}–{t['rest_soc_max_pct']:f}|", ""]
        if b:
            lines += [f"保证档上限 {b['through_year']:f} 年 / {b['through_efc']:f} EFC，"
                      f"保证 SOH {b['soh_pct']:f}%（{r['warranted_mwh']:f} MWh）。"
                      f"缺口 {r['shortfall_kwh']:f} kWh，违约金 {r['ld_usd']:f} 美元，"
                      f"最少补容 {r['augmentation_racks']:f} 架。", ""]
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
        if not r["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或放电量冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError, json.JSONDecodeError):
        print("[ERROR] 无法读取或解析 JSON 输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2 if args.strict_exit and isinstance(exc, DischargeConflict) else 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, default=fixed, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
