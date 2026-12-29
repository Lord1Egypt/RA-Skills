#!/usr/bin/env python3
"""物化视图与预聚合表的 30 天成本测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数仓物化视图（Materialized View）刷新成本 vs 实时查询扫描成本盈亏平衡测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本报告仅为成本测算辅助工具，不构成最终审计结论。"
DAYS = D("30")
MINUTES = DAYS * D("1440")
INTERVALS = tuple(map(D, ("5", "15", "60", "1440")))
MODES = {"full": "全量", "incremental": "增量"}
KEYS = (
    "queries_per_day", "avg_tb_scanned", "price_per_tb", "hits_30d",
    "refresh_runs_per_month", "refresh_compute_cost", "materialized_gb",
    "storage_rate", "slim_mv_query_scan_cost", "full_cost_per_run",
    "incremental_cost_per_run", "sla_minutes",
)


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?", token):
        raise ValueError("须用普通十进制，整数最多 24 位，小数最多 12 位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数字或十进制字符串")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n < 0 or n.adjusted() >= 24
            or not -12 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 数值越界")
    if key in ("hits_30d", "refresh_runs_per_month", "queries_per_day") and n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数")
    return n or D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def schedules(p, overhead):
    options = []
    for interval in INTERVALS:
        runs = MINUTES / interval
        for mode in MODES:
            cost = overhead + runs * p[mode + "_cost_per_run"]
            options.append(dict(mode=mode, interval_minutes=interval, runs=runs,
                                total_cost=cost, eligible=interval <= p["sla_minutes"]))
    best = min((o for o in options if o["eligible"]),
               key=lambda o: (o["total_cost"], o["interval_minutes"], o["mode"]),
               default=None)
    return options, best


def compare(view_id, p):
    if not p["sla_minutes"]:
        raise ValueError("sla_minutes 必须大于零")
    live = DAYS * p["queries_per_day"] * p["avg_tb_scanned"] * p["price_per_tb"]
    refresh = p["refresh_runs_per_month"] * p["refresh_compute_cost"]
    storage = p["materialized_gb"] * p["storage_rate"]
    slim = p["slim_mv_query_scan_cost"]
    spend = refresh + storage
    total = spend + slim
    savings = live - total
    roi = ((savings * D("100") / spend).quantize(D("0.01"), rounding=ROUND_HALF_UP)
           if spend else None)
    options, best = schedules(p, storage + slim)
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if savings < 0:
        alert("CRITICAL", "NEGATIVE_ROI", "物化月成本超过实时查询成本。")
    if not p["hits_30d"]:
        alert("WARNING", "ZERO_HITS", "近 30 天无下游命中，请复核保留必要性。")
    if best is None:
        alert("WARNING", "NO_FEASIBLE_SCHEDULE", "所有候选间隔均超过 SLA。")
    elif best["total_cost"] > live:
        alert("WARNING", "LIVE_CHEAPER", "实时查询比所有可行候选更便宜。")
    return dict(id=view_id, hits_30d=p["hits_30d"], sla_minutes=p["sla_minutes"],
                live_cost=live, refresh_cost=refresh, storage_cost=storage,
                slim_mv_query_scan_cost=slim, mv_total_cost=total, net_savings=savings,
                roi_pct=roi, candidates=options, recommendation=best, alerts=alerts)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"views"}:
        raise ValueError("顶层仅允许 views")
    rows = data["views"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("views 须含 1 至 1000 条记录")
    seen = set()
    results = []
    with localcontext() as ctx:
        # Three 36-digit inputs plus the month factor and ROI division guard digits.
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or set(row) != {"id", *KEYS}:
                raise ValueError(f"views[{index}] 字段缺失或多余")
            name = row["id"]
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.\-\u4e00-\u9fff]{1,64}", name):
                raise ValueError(f"views[{index}] id 无效")
            if name in seen:
                raise ValueError(f"views[{index}] id 重复")
            seen.add(name)
            try:
                results.append(compare(name, {k: number(row[k], k) for k in KEYS}))
            except ValueError as exc:
                raise ValueError(f"views[{index}] {exc}") from exc
    return dict(policy=POLICY, disclaimer=NOTICE, views=results)


def schedule_label(option):
    return f"{MODES[option['mode']]}每 {plain(option['interval_minutes'])} 分钟"


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"按 30 天计，金额单位为美元。业务时效 SLA 与候选间隔均为{report['policy']}。"]
    for v in report["views"]:
        roi = "投入为零，未定义" if v["roi_pct"] is None else plain(v["roi_pct"]) + "%"
        lines.extend(["", "## " + v["id"], "",
                      f"近 30 天命中 {plain(v['hits_30d'])} 次，SLA 上限 {plain(v['sla_minutes'])} 分钟。",
                      "", "|实时扫描|刷新|存储|物化扫描|物化合计|净节省|ROI|",
                      "|---:|---:|---:|---:|---:|---:|---:|",
                      "|" + "|".join(plain(v[k]) for k in (
                          "live_cost", "refresh_cost", "storage_cost", "slim_mv_query_scan_cost",
                          "mv_total_cost", "net_savings")) + "|" + roi + "|", ""])
        for a in v["alerts"]:
            lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
        if not v["alerts"]:
            lines.append("无预警。")
        best = v["recommendation"]
        choice = schedule_label(best) + "，月成本 " + plain(best["total_cost"]) if best else "无可行方案"
        lines.extend(["", "最低成本可行刷新方案为" + choice + "。", "",
                      "|刷新方案|月次数|月总成本|满足 SLA|", "|---|---:|---:|---|"])
        for o in v["candidates"]:
            lines.append(f"|{schedule_label(o)}|{plain(o['runs'])}|{plain(o['total_cost'])}|"
                         f"{'是' if o['eligible'] else '否'}|")
    return "\n".join(lines)


def build_demo_data():
    base = dict(id="daily_summary", queries_per_day=100, avg_tb_scanned="0.5",
                price_per_tb=5, hits_30d=3000, refresh_runs_per_month=720,
                refresh_compute_cost=2, materialized_gb=100, storage_rate="0.02",
                slim_mv_query_scan_cost=30, full_cost_per_run=2,
                incremental_cost_per_run="0.4", sla_minutes=60)
    return dict(views=[base, dict(base, id="idle_rollup", queries_per_day=0,
                                  hits_30d=0, slim_mv_query_scan_cost=0, sla_minutes=15)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = decode(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=plain, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for v in report["views"] for a in v["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
