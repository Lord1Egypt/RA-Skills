#!/usr/bin/env python3
"""制造产线 OEE、节拍与瓶颈核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "制造产线 OEE（时间开动率/性能/良率）、节拍时间（Takt Time）与瓶颈工位产能核算器"
ZERO = D("0")
HUNDRED = D("100")
STATION_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,31}")
LOSSES = {
    "breakdowns": "故障",
    "setup_changeover": "准备与换型",
    "minor_stops": "微停",
    "reduced_speed": "降速",
    "startup_rejects": "启动不良",
    "production_scrap": "生产报废",
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, key, *, positive=False, count=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", v):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    if (not n.is_finite() or not ZERO <= n <= D("1000000000000")
            or n.as_tuple().exponent < -6 or (positive and not n)
            or (count and n != n.to_integral_value())):
        raise ValueError(f"{key} 超出范围或精度错误，件数须为整数")
    return n if n else ZERO


def fixed(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b, *, preserve_positive=False):
    value = a / b
    rounded = value.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    if preserve_positive and value > ZERO and not rounded:
        # 最小节拍为 0.000001 秒 / 10^12 件，十八位小数足以避免显示为零。
        rounded = value.quantize(D("0.000000000000000001"), rounding=ROUND_HALF_UP)
    return fixed(rounded)


def ceiling(a, b):
    whole, remainder = divmod(a, b)
    return whole + D("1") if remainder else whole


def line_audit(data, alerts):
    available = number(data["available_s"], "available_s", positive=True)
    demand = number(data["customer_demand"], "customer_demand", positive=True, count=True)
    stations = data["stations"]
    if not isinstance(stations, list) or not 1 <= len(stations) <= 1000:
        raise ValueError("stations 需要 1 至 1000 个工位")
    cycles = {}
    for row in stations:
        fields(row, "id cycle_s")
        key = row["id"]
        if not isinstance(key, str) or not STATION_ID.fullmatch(key):
            raise ValueError("工位 id 格式无效")
        if key in cycles:
            raise ValueError("工位 id 重复")
        cycles[key] = number(row["cycle_s"], "cycle_s", positive=True)

    slowest = max(cycles.values())
    work = sum(cycles.values(), ZERO)
    dedicated = ZERO
    rows = []
    for key, cycle in cycles.items():
        required = ceiling(cycle * demand, available)
        dedicated += required
        over = cycle * demand > available
        if over:
            alerts.append(dict(level="CRITICAL", code="TAKT_EXCEEDED",
                               message=f"工位 {key} 周期超过节拍，存在需求缺口。"))
        rows.append(dict(id=key, cycle_s=fixed(cycle), capacity=fixed(available // cycle),
                         min_parallel=fixed(required), over_takt=over))
    return dict(takt_s=ratio(available, demand, preserve_positive=True),
                capacity=fixed(available // slowest),
                bottleneck_ids=[k for k, c in cycles.items() if c == slowest],
                balance_pct=ratio(work * HUNDRED, D(len(cycles)) * slowest),
                min_headcount=fixed(ceiling(work * demand, available)),
                dedicated_positions=fixed(dedicated), stations=rows)


def pareto(parts):
    total = sum(parts.values(), ZERO)
    rows = []
    cumulative = ZERO
    for code, seconds in sorted(parts.items(), key=lambda item: -item[1]):
        cumulative += seconds
        rows.append(dict(code=code, seconds=fixed(seconds),
                         share_pct=ratio(seconds * HUNDRED, total) if total else "0",
                         cumulative_pct=ratio(cumulative * HUNDRED, total) if total else "0"))
    return dict(total_s=fixed(total), pareto=rows)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "planned_s breakdown_s setup_s minor_stop_s ideal_cycle_s total_count "
           "good_count startup_rejects available_s customer_demand stations", "oee_floor_pct")
    planned = number(data["planned_s"], "planned_s", positive=True)
    breakdown = number(data["breakdown_s"], "breakdown_s")
    setup = number(data["setup_s"], "setup_s")
    minor = number(data["minor_stop_s"], "minor_stop_s")
    ideal = number(data["ideal_cycle_s"], "ideal_cycle_s", positive=True)
    total = number(data["total_count"], "total_count", count=True, positive=True)
    good = number(data["good_count"], "good_count", count=True)
    startup = number(data["startup_rejects"], "startup_rejects", count=True)
    floor = number(data.get("oee_floor_pct", 85), "oee_floor_pct")
    run = planned - breakdown - setup
    if run <= ZERO or minor >= run:
        raise ValueError("运行时间须为正，微停须小于运行时间")
    if good + startup > total:
        raise ValueError("良品与启动不良合计超过总产量")
    if floor > HUNDRED:
        raise ValueError("OEE 下限超过 100%")

    net = ideal * total
    productive = ideal * good
    alerts = []
    losses = None
    if net > run:
        alerts.append(dict(level="CRITICAL", code="PERFORMANCE_OVER_100",
                           message="性能超过 100%，请复核理想周期、计数与运行时间。"))
    elif net + minor > run:
        alerts.append(dict(level="CRITICAL", code="MINOR_STOP_CONFLICT",
                           message="微停超出性能损失，请核对时间归属。"))
    else:
        losses = pareto(dict(breakdowns=breakdown, setup_changeover=setup,
                             minor_stops=minor, reduced_speed=run - net - minor,
                             startup_rejects=startup * ideal,
                             production_scrap=(total - good - startup) * ideal))
    # 约去 A×P×Q 中的运行时间和总产量，避免中间舍入。
    if productive * HUNDRED < floor * planned:
        alerts.append(dict(level="WARNING", code="OEE_BELOW_FLOOR",
                           message="OEE 低于拟议下限。"))
    line = line_audit(data, alerts)
    return dict(skill_id="156_factory_oee_takt_bottleneck", policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅为辅助核算工具，不构成最终审计结论或交付承诺。",
                oee_floor_pct=fixed(floor), run_s=fixed(run),
                availability_pct=ratio(run * HUNDRED, planned),
                performance_pct=ratio(net * HUNDRED, run),
                quality_pct=ratio(good * HUNDRED, total),
                oee_pct=ratio(productive * HUNDRED, planned),
                losses=losses, line=line, alerts=alerts)


def build_demo_data():
    return dict(planned_s=28800, breakdown_s=1200, setup_s=600, minor_stop_s=300,
                ideal_cycle_s=30, total_count=800, good_count=780, startup_rejects=5,
                available_s=28800, customer_demand=900,
                stations=[dict(id="S1", cycle_s=28), dict(id="S2", cycle_s=36),
                          dict(id="S3", cycle_s=32)])


def render_markdown(r):
    line = r["line"]
    bottlenecks = "、".join(f"`{key}`" for key in line["bottleneck_ids"])
    lines = [f"# {TITLE}", "", r["disclaimer"],
             f"下限 {r['oee_floor_pct']}%（{r['policy']}）。判定使用未舍入值。",
             "", "## 风险提示", ""]
    for alert in r["alerts"]:
        message = alert["message"]
        if alert["code"] == "TAKT_EXCEEDED":
            # 超节拍提示中唯一的 ASCII 标识符是工位 id，原始 JSON 保留纯文本。
            message = STATION_ID.sub(r"`\g<0>`", message, count=1)
        lines.append(f"- **{alert['level']}** {alert['code']}　{message}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 设备综合效率", "",
              f"运行 {r['run_s']} 秒，时间开动率 {r['availability_pct']}%，"
              f"性能 {r['performance_pct']}%，良率 {r['quality_pct']}%，OEE **{r['oee_pct']}%**。",
              "", "## 六大损失", ""]
    if r["losses"] is None:
        lines.append("数据冲突，暂停损失分解，效率指标仅供排查。")
    else:
        lines += [f"合计 {r['losses']['total_s']} 秒。", "",
                  "|类别|秒|占比|累计占比|", "|---|---:|---:|---:|"]
        for row in r["losses"]["pareto"]:
            lines.append(f"|{LOSSES[row['code']]}|{row['seconds']}|{row['share_pct']}%|"
                         f"{row['cumulative_pct']}%|")
    lines += ["", "## 节拍与产能", "",
              f"节拍 {line['takt_s']} 秒/件，瓶颈 {bottlenecks}，"
              f"理论产能 {line['capacity']} 件，平衡效率 {line['balance_pct']}%。",
              f"可拆分作业的人数下界 {line['min_headcount']}，专岗所需总席位 {line['dedicated_positions']}。",
              "", "|工位|周期（秒）|产能（件）|最少并行数|超节拍|", "|---|---:|---:|---:|---|"]
    for s in line["stations"]:
        lines.append(f"|`{s['id']}`|{s['cycle_s']}|{s['capacity']}|{s['min_parallel']}|"
                     f"{'是' if s['over_takt'] else '否'}|")
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受有限普通十进制数，最多 13 位整数和 6 位小数")
    return D(token)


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
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=decimal_token, parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
