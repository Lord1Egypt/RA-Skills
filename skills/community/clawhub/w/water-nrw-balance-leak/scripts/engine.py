#!/usr/bin/env python3
"""供水管网水量平衡与夜间漏失审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "供水管网产销差（NRW）IWA 水量平衡表、漏损率与夜间最小流量漏失指数审计器"
NOTICE = "仅作辅助排查，不构成最终审计结论或爆管确诊。水量不平衡时指标仅供复核。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
LIMITS = {"a_max": 2, "b_max": 4, "c_max": 8, "burst_m3h": 5}
VOLUMES = {
    "input_m3": "系统输入",
    "billed_metered_m3": "计费计量",
    "billed_unmetered_m3": "计费未计量",
    "unbilled_authorized_m3": "未计费授权",
    "meter_under_m3": "水表少计",
    "unauthorized_m3": "未授权用水",
    "real_m3": "物理漏失",
}
TOTALS = {
    "billed_m3": "计费合计",
    "authorized_m3": "授权用水",
    "apparent_m3": "表观损失",
    "losses_m3": "水损合计",
    "accounted_m3": "分项总和",
    "gap_m3": "输入减分项总和",
    "nrw_m3": "无收益水量",
}
NETWORK = ("mains_km", "connections", "private_km", "pressure_m")
TIME = r"(?:[01][0-9]|2[0-3]):[0-5][0-9]"


def fields(obj, required, optional=()):
    keys = set(required)
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {', '.join(required)}")


def literal(token):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,6})?", token):
        raise ValueError("须用普通十进制，整数最多15位，小数最多6位")
    return D(token)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为数字")
    if isinstance(value, D) and not value.is_finite():
        raise ValueError(f"{key} 必须有限")
    n = literal(str(value))
    if n < 0 or (positive and not n):
        raise ValueError(f"{key} 须为{'正数' if positive else '非负数'}")
    return n or D(0)


def fixed(n):
    return format(n, "f") if n else "0"


def ratio(n):
    return fixed(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def balance(row, alerts):
    fields(row, VOLUMES)
    v = {k: number(row[k], k, k == "input_m3") for k in VOLUMES}
    supply = v["input_m3"]
    billed = v["billed_metered_m3"] + v["billed_unmetered_m3"]
    authorized = billed + v["unbilled_authorized_m3"]
    apparent = v["meter_under_m3"] + v["unauthorized_m3"]
    losses = apparent + v["real_m3"]
    accounted = authorized + losses
    gap = supply - accounted
    if gap:
        alerts.append(dict(level="CRITICAL", code="BALANCE_MISMATCH",
                           message="输入与分项总和不符，请核对年度及计量边界。"))
    nrw = supply - billed
    v.update(billed_m3=billed, authorized_m3=authorized, apparent_m3=apparent,
             losses_m3=losses, accounted_m3=accounted, gap_m3=gap, nrw_m3=nrw)
    result = {k: fixed(n) for k, n in v.items()}
    result.update(nrw_pct=ratio(nrw * D(100) / supply),
                  physical_pct=ratio(v["real_m3"] * D(100) / supply))
    return result


def infrastructure(row, real, limits, alerts):
    fields(row, NETWORK)
    lm, nc, lp, pressure = (number(row[k], k, k != "private_km") for k in NETWORK)
    if nc != nc.to_integral_value():
        raise ValueError("connections 须为整数")
    daily = (D(18) * lm + D("0.80") * nc + D(25) * lp) * pressure
    annual = daily * D(365)
    actual = real * D(1000)
    # 用年总量交叉相乘，避免显示精度影响分级。
    grade = "D"
    for letter in "ABC":
        if actual <= annual * limits[letter.lower() + "_max"]:
            grade = letter
            break
    if grade in ("C", "D"):
        alerts.append(dict(level="WARNING", code="HIGH_ILI", message="ILI 偏高，建议复核漏损。"))
    return dict(uarl_l_day=fixed(daily), carl_l_day=ratio(actual / D(365)),
                ili=ratio(actual / annual), grade=grade)


def night(row, seen, threshold, alerts):
    fields(row, ("id", "legitimate_m3h", "previous_net_m3h", "samples"))
    code = row["id"]
    if not isinstance(code, str) or not re.fullmatch(r"DMA-[0-9]{1,6}", code) or code in seen:
        raise ValueError("DMA 编号无效或重复")
    seen.add(code)
    use = number(row["legitimate_m3h"], "legitimate_m3h")
    previous = number(row["previous_net_m3h"], "previous_net_m3h")
    if not isinstance(row["samples"], list):
        raise ValueError("samples 须为数组")
    last = ""
    best = None
    for sample in row["samples"]:
        fields(sample, ("time", "flow_m3h"))
        t = sample["time"]
        if not isinstance(t, str) or not re.fullmatch(TIME, t) or t <= last:
            raise ValueError(f"{code} 时间须为同日 HH:MM 且严格递增")
        last = t
        flow = number(sample["flow_m3h"], "flow_m3h")
        if "02:00" <= t < "04:00" and (best is None or flow < best[0]):
            best = flow, t
    if best is None or best[0] < use:
        raise ValueError(f"{code} 缺少窗口采样或合法夜用量超过最小流量")
    flow, t = best
    net = flow - use
    step = net - previous
    if step >= threshold:
        alerts.append(dict(level="CRITICAL", code="MNF_BURST",
                           message=f"{code} 夜间净漏量突增，疑似爆管，请现场核查。"))
    return dict(id=code, time=t, mnf_m3h=fixed(flow), legitimate_m3h=fixed(use),
                net_m3h=fixed(net), previous_net_m3h=fixed(previous), step_m3h=fixed(step))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("annual", "network", "dmas"), ("thresholds",))
        overrides = data.get("thresholds", {})
        fields(overrides, (), LIMITS)
        limits = {k: number(overrides.get(k, default), k, True) for k, default in LIMITS.items()}
        if not limits["a_max"] < limits["b_max"] < limits["c_max"]:
            raise ValueError("ILI 上限须严格递增")
        if not isinstance(data["dmas"], list) or not data["dmas"]:
            raise ValueError("dmas 须为非空数组")
        alerts = []
        water = balance(data["annual"], alerts)
        index = infrastructure(data["network"], D(water["real_m3"]), limits, alerts)
        seen = set()
        areas = [night(row, seen, limits["burst_m3h"], alerts) for row in data["dmas"]]
        return dict(policy=POLICY, thresholds={k: fixed(n) for k, n in limits.items()},
                    disclaimer=NOTICE, balance=water, leakage=index, dmas=areas, alerts=alerts)


def build_demo_data():
    return dict(
        annual=dict(input_m3=1000000, billed_metered_m3=740000, billed_unmetered_m3=10000,
                    unbilled_authorized_m3=20000, meter_under_m3=18000,
                    unauthorized_m3=12000, real_m3=200000),
        network=dict(mains_km=80, connections=3000, private_km=20, pressure_m=30),
        dmas=[dict(id=code, legitimate_m3h=2, previous_net_m3h=3,
                   samples=[dict(time="02:00", flow_m3h=15), dict(time="03:30", flow_m3h=q)])
              for code, q in (("DMA-01", 5), ("DMA-02", 11))])


def render_markdown(r):
    w, i, p = r["balance"], r["leakage"], r["thresholds"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## IWA 年度水量平衡", "", "|项目|水量（m³）|", "|---|---:|"]
    lines.extend(f"|{label}|{w[k]}|" for k, label in (VOLUMES | TOTALS).items())
    lines += ["", f"产销差率（NRW）{w['nrw_pct']}%，物理漏损率 {w['physical_pct']}%。",
              "", "## 漏失指数", "",
              f"UARL {i['uarl_l_day']} L/日，CARL {i['carl_l_day']} L/日，ILI {i['ili']}，等级 {i['grade']}。",
              "", f"阈值（{r['policy']}）A/B/C 上限依次为 {p['a_max']}、{p['b_max']}、{p['c_max']}，"
              f"夜间增量 ≥ {p['burst_m3h']} m³/h 触发排查。",
              "", "## DMA 夜间最小流量（02:00 ≤ 时刻 < 04:00，m³/h）", "",
              "|分区|时刻|MNF|合法夜用|净漏量|上夜净漏量|增量|", "|---|---|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(row.values()) + "|" for row in r["dmas"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_data(path):
    raw = sys.stdin.buffer.read().decode("utf-8-sig") if path == Path("-") else path.read_text(encoding="utf-8-sig")
    return json.loads(raw, parse_float=literal,
                      parse_int=literal, parse_constant=literal, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
