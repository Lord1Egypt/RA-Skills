#!/usr/bin/env python3
"""离线估算表级清理触发线与冻结维护余量。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据库事务回卷与冻结预警"
POLICY = "所有规则与阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助工具，不构成最终审计结论，须由数据库专业人员复核。"
ZERO = D("0")
XID_MAX = D("2147483647")
REQUIRED = "table_id live_tuples dead_tuples vacuum_threshold vacuum_scale_factor xid_age freeze_limit maintenance_hours"
REASONS = {
    "FREEZE_LIMIT": "已到或超过冻结限值",
    "NO_SLACK": "剩余时间不足或恰好覆盖维护",
    "MISSING_RATE": "缺少速率历史",
    "ZERO_RATE": "观测速率为零",
    "VACUUM_DUE": "死元组超过清理触发线",
}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_token(token):
    if "e" in token or "E" in token or len(token) > 32 or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅接受有限的普通十进制数")
    return D(token)


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_token,
                      parse_int=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(row, key, *, integral=False, maximum=D("999999999999999999")):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= maximum or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 超出范围或精度")
    if integral and n != n.to_integral_value():
        raise ValueError(f"{key} 必须是整数")
    return n or ZERO


def display(n, rounded=False):
    if n is None:
        return None
    if rounded:
        n = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(n.normalize(), "f") if n else "0"


def assess(row, seen):
    fields(row, REQUIRED, "xid_per_hour")
    name = row["table_id"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff][A-Za-z0-9_.\u4e00-\u9fff-]{0,63}", name):
        raise ValueError("table_id 格式无效")
    if name in seen:
        raise ValueError("table_id 重复")
    seen.add(name)
    live = number(row, "live_tuples", integral=True)
    dead = number(row, "dead_tuples", integral=True)
    base = number(row, "vacuum_threshold", integral=True)
    factor = number(row, "vacuum_scale_factor")
    age = number(row, "xid_age", integral=True, maximum=XID_MAX)
    limit = number(row, "freeze_limit", integral=True, maximum=XID_MAX)
    if not limit:
        raise ValueError("freeze_limit 必须为正")
    duration = number(row, "maintenance_hours")
    rate = number(row, "xid_per_hour") if "xid_per_hour" in row else None

    trigger = base + live * factor
    due = dead > trigger
    remaining = max(ZERO, limit - age)
    runway = slack = None
    alerts = []
    if not remaining:
        runway = ZERO
        slack = -duration
        alerts.append("FREEZE_LIMIT")
    elif rate:
        runway = remaining / rate
        # Subtract in XIDs first so equal recurring quotients sort as ties.
        spare = remaining - duration * rate
        slack = spare / rate
        if spare <= ZERO:
            alerts.append("NO_SLACK")
    critical = bool(alerts)
    if not rate:
        alerts.append("MISSING_RATE" if rate is None else "ZERO_RATE")
    if due:
        alerts.append("VACUUM_DUE")
    level = "CRITICAL" if critical else "WARNING" if alerts else "OK"
    result = dict(table_id=name, live_tuples=display(live), dead_tuples=display(dead),
                  vacuum_threshold=display(base), vacuum_scale_factor=display(factor),
                  vacuum_trigger=display(trigger), vacuum_due=due, xid_age=display(age),
                  freeze_limit=display(limit), remaining_xids=display(remaining),
                  xid_per_hour=display(rate), maintenance_hours=display(duration),
                  runway_hours=display(runway, True), slack_hours=display(slack, True),
                  level=level, alerts=alerts)
    return (slack is None, slack, name), result


def calculate(data):
    fields(data, "tables")
    if not isinstance(data["tables"], list) or not data["tables"]:
        raise ValueError("tables 必须为非空数组")
    with localcontext() as ctx:
        # Inputs have at most 30 significant digits. Keep guard digits for
        # comparing differences of two quotients with distinct denominators.
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        seen = set()
        ranked = sorted(assess(row, seen) for row in data["tables"])
        tables = [row for _, row in ranked]
        levels = {row["level"] for row in tables}
        level = next(item for item in ("CRITICAL", "WARNING", "OK") if item in levels)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, level=level, tables=tables)


def build_demo_data():
    common = dict(live_tuples=10000, vacuum_threshold=50, vacuum_scale_factor="0.1",
                  freeze_limit=200000000, maintenance_hours="1.5")
    return {"tables": [
        dict(common, table_id="archive", dead_tuples=80, xid_age=80000000, xid_per_hour=100000),
        dict(common, table_id="queue", dead_tuples=1200, xid_age=199900000, xid_per_hour=100000),
        dict(common, table_id="stage", dead_tuples=1050, xid_age=90000000),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", f"总体等级 **{report['level']}**",
             "", "## 按维护余量升序排列（未知置后）", "",
             "|表|等级|死元组 / 触发线|年龄 / 冻结限值|剩余 XID|XID/小时|剩余小时|维护小时|余量小时|提示|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in report["tables"]:
        reasons = "；".join(REASONS[a] for a in r["alerts"]) or "无"
        lines.append(f"|`{r['table_id']}`|{r['level']}|{r['dead_tuples']} / {r['vacuum_trigger']}|"
                     f"{r['xid_age']} / {r['freeze_limit']}|{r['remaining_xids']}|"
                     f"{r['xid_per_hour'] or '未知'}|{r['runway_hours'] or '未知'}|"
                     f"{r['maintenance_hours']}|{r['slack_hours'] or '未知'}|{reasons}|")
    return "\n".join(lines + ["", "剩余时间与余量显示至两位小数，判级使用舍入前的值。"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="离线 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
