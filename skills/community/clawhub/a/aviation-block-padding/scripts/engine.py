#!/usr/bin/env python3
"""单机连续航段延误核算，时间轴使用 UTC 分钟。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "航班轮转延误吸收核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或运行放行依据。"
ZERO = D("0")
EFFECTS = ("flight_gained", "flight_absorbed", "ground_gained", "ground_absorbed")


def token(raw):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:[.][0-9]{1,6})?", raw):
        raise ValueError("仅接受普通十进制分钟，整数最多24位，小数最多6位")
    return D(raw)


def minutes(value, field, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{field} 必须为十进制数")
    n = token(str(value))
    if n < ZERO or (positive and not n):
        raise ValueError(f"{field} 超出允许范围")
    return n or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(source):
    return json.loads(source, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("航段或站点标识无效")
    return value


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(
            "[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:00)?Z", value):
        raise ValueError("计划时间须为整分钟 UTC，末尾为 Z")
    dt = datetime.fromisoformat(value[:-1])
    return D(dt.toordinal()) * D(1440) + D(dt.hour) * D(60) + D(dt.minute)


def plain(n):
    raw = format(n or ZERO, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def show(n):
    return plain(n.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return rotation(data)


def rotation(data):
    fields(data, "initial_delay legs", "critical_delay")
    initial = minutes(data["initial_delay"], "initial_delay")
    limit = minutes(data.get("critical_delay", "30"), "critical_delay", True)
    if not isinstance(data["legs"], list) or not data["legs"]:
        raise ValueError("legs 必须为非空数组")

    seen = set()
    rows = []
    totals = dict.fromkeys(EFFECTS, ZERO)
    prev_end = prev_station = actual_end = None
    delay = initial
    for leg in data["legs"]:
        fields(leg, "id origin destination departure_utc arrival_utc actual_block min_turn")
        key, origin, destination = (identifier(leg[k]) for k in ("id", "origin", "destination"))
        if key in seen:
            raise ValueError("航段 ID 重复")
        seen.add(key)
        start, end = utc(leg["departure_utc"]), utc(leg["arrival_utc"])
        if end <= start or (prev_end is not None and start < prev_end):
            raise ValueError("计划时序错误或航段重叠")
        block = minutes(leg["actual_block"], "actual_block", True)
        turn = minutes(leg["min_turn"], "min_turn")
        if prev_end is None:
            if turn:
                raise ValueError("首段 min_turn 应为零")
            departure = start + initial
        else:
            if origin != prev_station:
                raise ValueError("站点衔接中断")
            departure = max(start, actual_end + turn)

        dep_delay = departure - start
        actual_end = departure + block
        arr_delay = max(ZERO, actual_end - end)
        # 保留真实到达时刻供后段使用，提前量本身不计作吸收。
        effects = dict(flight_gained=max(ZERO, arr_delay - dep_delay),
                       flight_absorbed=max(ZERO, dep_delay - arr_delay),
                       ground_gained=max(ZERO, dep_delay - delay),
                       ground_absorbed=max(ZERO, delay - dep_delay))
        for name, amount in effects.items():
            totals[name] += amount
        rows.append(dict(id=key, origin=origin, destination=destination,
                         departure_utc=leg["departure_utc"], arrival_utc=leg["arrival_utc"],
                         scheduled_block=show(end - start), actual_block=plain(block),
                         min_turn=plain(turn), departure_delay=show(dep_delay),
                         arrival_delay=show(arr_delay), arrival_offset=show(actual_end - end),
                         **{k: show(v) for k, v in effects.items()}))
        prev_end, prev_station, delay = end, destination, arr_delay

    expected = (initial + totals["flight_gained"] - totals["flight_absorbed"]
                + totals["ground_gained"] - totals["ground_absorbed"])
    gap = delay - expected
    status = "CRITICAL" if gap or delay >= limit else "WARNING" if delay else "OK"
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                critical_delay=plain(limit), initial_delay=plain(initial), legs=rows,
                totals={k: plain(v) for k, v in totals.items()},
                final_delay=plain(delay), reconciled_delay=plain(expected), difference=plain(gap))


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"最低过站与末段红线均为{POLICY}。末段到达延误达到 {r['critical_delay']} 分钟触发红线。",
             "", f"**{r['status']}**　初始延误 {r['initial_delay']} 分钟，末段到达延误 {r['final_delay']} 分钟。",
             "", "## 逐段核算（分钟，明细延误及变动四舍五入至两位）", "",
             "|航段|站点|计划出发 UTC|计划到达 UTC|计划/实际轮挡|最低过站|出发延误|到达偏差|到达延误|地面新增|地面吸收|飞行新增|飞行吸收|",
             "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a in r["legs"]:
        lines.append(f"|`{a['id']}`|`{a['origin']}` → `{a['destination']}`|{a['departure_utc']}|"
                     f"{a['arrival_utc']}|{a['scheduled_block']}/{a['actual_block']}|{a['min_turn']}|"
                     f"{a['departure_delay']}|{a['arrival_offset']}|{a['arrival_delay']}|"
                     f"{a['ground_gained']}|{a['ground_absorbed']}|{a['flight_gained']}|{a['flight_absorbed']}|")
    t = r["totals"]
    lines += ["", "## 精确对账（分钟）", "",
              f"初始 {r['initial_delay']} + 飞行新增 {t['flight_gained']} − 飞行吸收 {t['flight_absorbed']}"
              f" + 地面新增 {t['ground_gained']} − 地面吸收 {t['ground_absorbed']} = {r['reconciled_delay']}，"
              f"末段实算与对账值之差为 {r['difference']}。"]
    return "\n".join(lines)


def build_demo_data():
    def leg(key, a, b, dep, arr, block, turn):
        return dict(id=key, origin=a, destination=b, departure_utc=f"2030-01-01T{dep}Z",
                    arrival_utc=f"2030-01-01T{arr}Z", actual_block=block, min_turn=turn)

    return dict(initial_delay=20, legs=[
        leg("L1", "S1", "S2", "08:00", "09:00", 55, 0),
        leg("L2", "S2", "S3", "09:45", "10:45", 60, 30),
        leg("L3", "S3", "S4", "11:05", "12:05", 80, 30)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
