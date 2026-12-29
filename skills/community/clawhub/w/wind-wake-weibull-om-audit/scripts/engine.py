#!/usr/bin/env python3
"""风电场年发电量及运维质保辅助核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "风电场风机尾流折损（Wake Loss）、威布尔风速容量因子与运维可利用率质保核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或违约金认定。"
ZERO, ONE, HUNDRED, YEAR = map(D, ("0", "1", "100", "8760"))
MAX_INPUT = D("999999999999999999.999999999999")
LOSSES = ("wake", "electrical", "icing_soiling", "environmental", "availability")
LABELS = ("尾流", "电气", "覆冰及污损", "环保限发", "可利用率损失")
DEFAULTS = dict(tba_pct=97, pba_pct=98, shortfall_pct=5)
Z75 = D("0.67448975019608174320")
Z90 = D("1.28155156554460046697")


class EnergyConflict(ValueError):
    """日志电量与已声明的状态或区间容量不一致。"""


def number(v, key, upper=MAX_INPUT, positive=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if not isinstance(v, D) and not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", str(v)):
        raise ValueError(f"{key} 数值格式错误")
    n = D(v)
    if (not n.is_finite() or not ZERO <= n <= upper or n.as_tuple().exponent < -12
            or (positive and not n)):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("禁止科学计数法")
    return number(raw, "JSON")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    if not isinstance(obj[key], list) or not obj[key]:
        raise ValueError(f"{key} 必须为非空数组")
    return obj[key]


def survival(speed, k, c):
    if not speed:
        return ONE
    exponent = ((speed / c).ln() * k).exp()
    return (-exponent).exp()


def yield_report(data, count, rated):
    k = number(data["k"], "k", D("20"), True)
    c = number(data["c"], "c", D("100"), True)
    sigma = number(data["uncertainty_pct"], "uncertainty_pct", HUNDRED)
    losses = data["loss_pct"]
    fields(losses, " ".join(LOSSES))
    curve, bins = [], []
    last = mean = ZERO
    for row in rows(data, "curve"):
        fields(row, "low high mw")
        low = number(row["low"], "low", D("100"))
        high = number(row["high"], "high", D("100"))
        power = number(row["mw"], "mw", rated)
        if low < last or high <= low:
            raise ValueError("风速区间逆序、重叠或为空")
        last = high
        mass = survival(low, k, c) - survival(high, k, c)
        curve.append((low, high, power))
        bins.append(dict(low=low, high=high, mw=power, probability=mass))
        mean += mass * power
    if not any(p for _, _, p in curve):
        raise ValueError("功率曲线无正功率")
    capacity = count * rated * YEAR
    gross = net = mean * count * YEAR
    stages = []
    for key in LOSSES:
        pct = number(losses[key], key, HUNDRED)
        net *= ONE - pct / HUNDRED
        stages.append(dict(stage=key, loss_pct=pct, remaining_mwh=net))
    deviation = net * sigma / HUNDRED
    return curve, dict(k=k, c=c, rated_mw=rated, turbine_count=count, bins=bins,
                       gross_mwh=gross, stages=stages, net_mwh=net,
                       net_cf_pct=net * HUNDRED / capacity, uncertainty_pct=sigma,
                       p50_mwh=net, p75_mwh=max(ZERO, net - Z75 * deviation),
                       p90_mwh=max(ZERO, net - Z90 * deviation))


def availability(logs, rated, limits, alert):
    end = running = down = grid = force = actual = lost = ZERO
    for log in logs:
        fields(log, "start_h end_h status actual_mwh lost_oem_mwh")
        start = number(log["start_h"], "start_h")
        stop = number(log["end_h"], "end_h")
        if start != end or stop <= start:
            raise ValueError("日志须从 0 连续递增，无重叠或缺口")
        hours, end = stop - start, stop
        energy = number(log["actual_mwh"], "actual_mwh")
        loss = number(log["lost_oem_mwh"], "lost_oem_mwh")
        status = log["status"]
        if status not in ("RUN", "OEM", "GRID", "FORCE_MAJEURE"):
            raise ValueError("未知 SCADA 状态")
        if (energy + loss > hours * rated or (status != "OEM" and loss)
                or (status != "RUN" and energy)):
            raise EnergyConflict("电量与状态或额定容量冲突")
        if status == "RUN":
            running += hours
            actual += energy
        elif status == "OEM":
            down += hours
            lost += loss
        elif status == "GRID":
            grid += hours
        else:
            force += hours

    def check(key, numerator, denominator):
        if not denominator:
            alert("WARNING", key + "_UNDEFINED", f"{key} 分母为零，无法判定")
            return None
        limit = limits[key.lower() + "_pct"]
        if numerator * HUNDRED < limit * denominator:
            alert("CRITICAL", key + "_BREACH", f"{key} 低于质保线，触发拟议违约金复核")
        return numerator * HUNDRED / denominator

    return dict(run_h=running, oem_h=down, grid_h=grid, force_h=force,
                actual_mwh=actual, lost_oem_mwh=lost,
                tba_pct=check("TBA", running, running + down),
                pba_pct=check("PBA", actual, actual + lost))


def performance(samples, curve, rated, limit, alert):
    checks, used = [], set()
    for sample in samples:
        fields(sample, "speed mw")
        speed = number(sample["speed"], "speed", D("100"))
        actual = number(sample["mw"], "mw", rated)
        match = next(((lo, p) for lo, hi, p in curve if lo <= speed < hi), None)
        if match is None or match[0] in used:
            raise ValueError("测点未匹配曲线或风速箱重复")
        low, expected = match
        used.add(low)
        gap = max(ZERO, expected - actual)
        breach = gap * HUNDRED > expected * limit
        if breach:
            alert("WARNING", "POWER_SHORTFALL", f"风速 {fmt(speed)} m/s 功率低于质保容差下限")
        checks.append(dict(speed=speed, measured_mw=actual, warranted_mw=expected,
                           shortfall_pct=gap * HUNDRED / expected if expected else None,
                           flagged=breach))
    return checks


def fmt(value):
    rounded = value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def serialize(obj):
    if isinstance(obj, D):
        return fmt(obj)
    if isinstance(obj, list):
        return [serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {key: serialize(v) for key, v in obj.items()}
    return obj


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 80, ROUND_HALF_UP
        fields(data, "k c rated_mw uncertainty_pct loss_pct curve turbines", "policy")
        policy = data.get("policy", {})
        fields(policy, "", " ".join(DEFAULTS))
        limits = {key: number(policy.get(key, default), key, HUNDRED)
                  for key, default in DEFAULTS.items()}
        rated = number(data["rated_mw"], "rated_mw", positive=True)
        turbines = rows(data, "turbines")
        curve, aep = yield_report(data, D(len(turbines)), rated)
        results, alerts, seen = [], [], set()
        for turbine in turbines:
            fields(turbine, "id logs samples")
            tid = turbine["id"]
            if (not isinstance(tid, str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}", tid)
                    or tid in seen):
                raise ValueError("机组 ID 格式无效或重复")
            seen.add(tid)

            def alert(level, code, message):
                alerts.append(dict(id=tid, level=level, code=code, message=message))

            warranty = availability(rows(turbine, "logs"), rated, limits, alert)
            checks = performance(rows(turbine, "samples"), curve, rated,
                                 limits["shortfall_pct"], alert)
            results.append(dict(id=tid, availability=warranty, checks=checks))
        return serialize(dict(title=TITLE, policy_status=POLICY, disclaimer=NOTICE,
                              policy=limits, aep=aep, turbines=results, alerts=alerts))


def render_markdown(report):
    a, p = report["aep"], report["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"质保参数均为{POLICY}。"
             f"TBA ≥ {p['tba_pct']}%，PBA ≥ {p['pba_pct']}%，功率容差 {p['shortfall_pct']}%。",
             "", "质保判定使用未舍入的交叉乘积。报告数值四舍五入至最多 12 位小数，"
             "显示值与阈值相等时仍可能触发预警。",
             "", "## 预警", ""]
    lines.extend(f"- **{x['level']}** `{x['id']}` {x['code']} {x['message']}"
                 for x in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 年发电量", "",
              f"{a['turbine_count']} 台 × {a['rated_mw']} MW，k={a['k']}，c={a['c']} m/s。"
              f"毛发电量 {a['gross_mwh']} MWh。", "",
              "|损失项|损失率|剩余电量 MWh|", "|---|---:|---:|"]
    lines.extend(f"|{label}|{s['loss_pct']}%|{s['remaining_mwh']}|"
                 for label, s in zip(LABELS, a["stages"]))
    lines += ["", f"净发电量 {a['net_mwh']} MWh，净容量因子 {a['net_cf_pct']}%。",
              f"相对标准差 {a['uncertainty_pct']}%，P50 / P75 / P90（MWh）"
              f"为 {a['p50_mwh']} / {a['p75_mwh']} / {a['p90_mwh']}。"]
    for t in report["turbines"]:
        w = t["availability"]
        lines += ["", f"## 机组 `{t['id']}`", "",
                  f"运行 {w['run_h']} h，厂商停机 {w['oem_h']} h，剔除电网 {w['grid_h']} h、"
                  f"不可抗力 {w['force_h']} h。实发 {w['actual_mwh']} MWh，"
                  f"厂商损失 {w['lost_oem_mwh']} MWh。",
                  f"TBA（%）{w['tba_pct'] or '无法判定'}，PBA（%）{w['pba_pct'] or '无法判定'}。",
                  "", "|风速 m/s|质保 MW|实测 MW|不足 %|超限|", "|---:|---:|---:|---:|---|"]
        lines.extend(f"|{x['speed']}|{x['warranted_mw']}|{x['measured_mw']}|"
                     f"{x['shortfall_pct'] or '不适用'}|{'是' if x['flagged'] else '否'}|"
                     for x in t["checks"])
    return "\n".join(lines)


def build_demo_data():
    def unit(tid, run, loss, measured):
        def log(start, stop, status, actual=0, lost=0):
            return dict(start_h=start, end_h=stop, status=status,
                        actual_mwh=actual, lost_oem_mwh=lost)
        return dict(id=tid, logs=[log(0, run, "RUN", 180), log(run, 100, "OEM", 0, loss),
                                  log(100, 102, "GRID"), log(102, 105, "FORCE_MAJEURE")],
                    samples=[dict(speed=12, mw=measured)])
    return dict(k=2, c=8, rated_mw=4, uncertainty_pct=9,
                loss_pct=dict(zip(LOSSES, (8, 2, 1, 3, 2))),
                curve=[dict(low=3, high=6, mw="0.4"), dict(low=6, high=9, mw="1.5"),
                       dict(low=9, high=12, mw=3), dict(low=12, high=25, mw=4)],
                turbines=[unit("WT-A", 98, 3, "3.8"), unit("WT-B", 96, 8, "3.7")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except EnergyConflict as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
