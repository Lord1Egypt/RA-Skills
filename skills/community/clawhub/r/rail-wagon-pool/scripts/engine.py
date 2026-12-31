#!/usr/bin/env python3
"""铁路货车周转保有量核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路货车周转保有量核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或调度指令。"
ZERO = D(0)
ONE = D(1)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,60}(?:\.[0-9]{1,30})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 60 位，小数最多 30 位")
    return D(token)


def parse_json(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key, *, fraction=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.as_tuple().exponent < -30:
            raise ValueError(f"{key} 数值无效")
        value = format(value, "f")
    n = decimal_token(str(value))
    if fraction:
        if not ZERO <= n < ONE:
            raise ValueError(f"{key} 必须在 [0,1) 内")
    elif n < ZERO or n != n.to_integral_value():
        raise ValueError(f"{key} 必须是非负整数")
    return n if n else ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def calculate(data):
    with localcontext() as ctx:
        # 两个 60 位整数相乘，最多累加十万条，另留 30 位比例精度。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "horizon departures reserve", "fleet")
    period = number(data["horizon"], "horizon")
    if not ONE <= period <= D(100000):
        raise ValueError("horizon 须为 1 至 100000")
    reserve = number(data["reserve"], "reserve", fraction=True)
    available = ONE - reserve
    fleet = number(data["fleet"], "fleet") if "fleet" in data else None
    rows = data["departures"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("departures 须有 1 至 100000 条记录")

    seen = set()
    previous = ZERO
    baseline = ZERO
    changes = [ZERO] * int(period)
    for row in rows:
        fields(row, "id slot count lag")
        label = row["id"]
        if (not isinstance(label, str) or not label or label.strip() != label
                or not label.isprintable() or label in seen):
            raise ValueError("id 须为唯一可打印字符串，非空且无首尾空格")
        seen.add(label)
        slot = number(row["slot"], "slot")
        if not previous <= slot < period:
            raise ValueError("slot 须从 0 起在周期内非递减排列")
        previous = slot
        count = number(row["count"], "count")
        lag = number(row["lag"], "lag")
        # 每个整周期覆盖所有时段。余段用环形差分，归还时段不占用。
        wraps, tail = divmod(lag, period)
        baseline += wraps * count
        if tail:
            end = slot + tail
            if end >= period:
                baseline += count
                end -= period
            changes[int(slot)] += count
            changes[int(end)] -= count

    commitments = []
    running = baseline
    for change in changes:
        running += change
        commitments.append(int(running))
    peak = D(max(commitments))
    # 精确商余避免临界值在取整前被四舍五入。
    whole, remainder = divmod(peak, available)
    required = whole + (ONE if remainder else ZERO)
    alerts = []
    if fleet is not None and fleet < required:
        alerts.append(dict(level="CRITICAL", code="FLEET_SHORTAGE",
                           message=f"现有保有量不足，缺 {int(required - fleet)} 辆。"))
    elif fleet == required and required:
        alerts.append(dict(level="WARNING", code="NO_HEADROOM",
                           message="现有保有量恰好满足需求，无额外余量。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, horizon=int(period),
                reserve=format(reserve, "f"), available_fraction=format(available, "f"),
                reserve_pct=format((reserve * D(100)).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f"),
                commitments=commitments, peak=int(peak),
                peak_slots=[i for i, value in enumerate(commitments) if value == peak],
                required_fleet=int(required), fleet=None if fleet is None else int(fleet),
                alerts=alerts)


def build_demo_data():
    return dict(horizon=4, reserve="0.15", fleet=40, departures=[
        dict(id="A", slot=0, count=12, lag=2),
        dict(id="B", slot=1, count=8, lag=4),
        dict(id="C", slot=3, count=10, lag=6)])


def render_markdown(r):
    fleet = r["fleet"] if r["fleet"] is not None else "未提供，未比较"
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"检修预留及保有量比较参数均为{POLICY}。",
             f"周期共 {r['horizon']} 个时段，预留比例 {r['reserve']}（约 {r['reserve_pct']}%），"
             f"可用比例 {r['available_fraction']}。", "",
             f"峰值 **{r['peak']} 辆**，所在时段 {', '.join(map(str, r['peak_slots']))}。",
             f"所需保有量 **{r['required_fleet']} 辆**，现有保有量（辆）为 {fleet}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 周期占用", "", "|时段|占用（辆）|", "|---:|---:|"]
    lines.extend(f"|{i}|{n}|" for i, n in enumerate(r["commitments"]))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="缺车时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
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
