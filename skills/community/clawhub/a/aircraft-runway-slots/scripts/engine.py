#!/usr/bin/env python3
"""单跑道固定顺序尾流间隔与吞吐复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跑道尾流间隔吞吐复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，不构成最终审计结论，不得用于实际运行放行或管制指令。"
ZERO = D("0")
HOUR = D("3600")
SCALE = D("0.01")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("秒数须为普通十进制，整数最多30位，小数最多12位")
    return D(token)


def seconds(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 数值无效")
        value = format(value, "f")
    n = decimal_token(str(value))
    if n < ZERO and key != "occupancy_s":
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("标识及尾流类别限1至64位字母、数字、下划线、点或短横线")
    return value


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象须且仅须包含 {required}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token,
                      object_pairs_hook=unique_object)


def validate(data):
    fields(data, "hour_start_s separations flights")
    start = seconds(data["hour_start_s"], "hour_start_s")
    if not isinstance(data["separations"], list):
        raise ValueError("separations 须为数组")
    pairs = {}
    for row in data["separations"]:
        fields(row, "leader follower separation_s")
        pair = label(row["leader"]), label(row["follower"])
        if pair in pairs:
            raise ValueError("有向配对重复")
        pairs[pair] = seconds(row["separation_s"], "separation_s")

    if not isinstance(data["flights"], list) or not data["flights"]:
        raise ValueError("flights 须为非空数组")
    flights = []
    ids = set()
    last = ZERO
    for row in data["flights"]:
        fields(row, "id wake request_s occupancy_s")
        fid, wake = label(row["id"]), label(row["wake"])
        if fid in ids:
            raise ValueError("航班标识重复")
        ids.add(fid)
        request = seconds(row["request_s"], "request_s")
        if request < last:
            raise ValueError("请求时刻必须非递减")
        last = request
        flights.append((fid, wake, request, seconds(row["occupancy_s"], "occupancy_s")))
    return start, pairs, flights


def display(n):
    if n is None:
        return None
    rounded = n.quantize(SCALE, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 30 integer + 12 fractional digits, with room for rolling and summing delays.
        ctx.prec = 90
        ctx.rounding = ROUND_HALF_UP
        start, pairs, flights = validate(data)
        end = start + HOUR
        rows, alerts = [], []
        count = total = ZERO
        previous = None
        for i, (fid, wake, request, occupancy) in enumerate(flights):
            separation = gap = None
            if i:
                _, leader, _, occupied = flights[i - 1]
                separation = pairs.get((leader, wake))
                if separation is None:
                    alerts.append(dict(level="CRITICAL", code="UNKNOWN_PAIR", id=fid,
                                       message=f"缺少有向间隔 {leader} → {wake}"))
                elif occupied >= ZERO:
                    gap = max(occupied, separation)
            if occupancy < ZERO:
                alerts.append(dict(level="CRITICAL", code="NEGATIVE_OCCUPANCY", id=fid,
                                   message="占用秒数为负"))
            usable = delay = inside = None
            if not alerts:
                usable = request if not i else max(request, previous + gap)
                delay = usable - request
                inside = start <= usable < end
                if inside:
                    count += D("1")
                total += delay
                previous = usable
            rows.append(dict(id=fid, wake=wake, request_s=display(request),
                             occupancy_s=display(occupancy), separation_s=display(separation),
                             gap_s=display(gap), usable_s=display(usable),
                             delay_s=display(delay), in_hour=inside))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    hour_start_s=display(start), hour_end_s=display(end),
                    movements=None if alerts else int(count),
                    total_delay_s=None if alerts else display(total), flights=rows, alerts=alerts)


def build_demo_data():
    return dict(hour_start_s=0, separations=[
        dict(leader="H", follower="M", separation_s=105),
        dict(leader="M", follower="M", separation_s=60)],
        flights=[dict(id="F1", wake="H", request_s=3400, occupancy_s=75),
                 dict(id="F2", wake="M", request_s=3450, occupancy_s=95),
                 dict(id="F3", wake="M", request_s=3590, occupancy_s=50),
                 dict(id="F4", wake="L", request_s=3660, occupancy_s=-5)])


def render_markdown(r):
    lines = [f"# {r['title']}", "", f"间隔与占用参数均为{r['policy']}。{r['disclaimer']}",
             "", f"统计窗口 [{r['hour_start_s']}, {r['hour_end_s']}) 秒。按舍入前数值判定。",
             "", "## 复核结果", ""]
    if r["alerts"]:
        lines.append("存在冲突，暂停整批汇总。首个冲突起不推算可用时刻。")
        # Validated labels cannot contain backticks or table delimiters.
        # UNKNOWN_PAIR messages also include both user-supplied wake labels.
        lines.extend(f"- **{a['level']}** {a['code']} · `{a['id']}` `{a['message']}`"
                     for a in r["alerts"])
    else:
        lines.append(f"窗口内 {r['movements']} 架次，全序列总延误 {r['total_delay_s']} 秒。")
    lines += ["", "## 顺序明细（秒）", "",
              "|标识|类别|请求|占用|尾流间隔|约束间隔|可用|延误|窗内|",
              "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in r["flights"]:
        cells = [f"`{row['id']}`", f"`{row['wake']}`"]
        cells.extend(row[k] for k in ("request_s", "occupancy_s", "separation_s",
                                      "gap_s", "usable_s", "delay_s"))
        cells.append({True: "是", False: "否", None: None}[row["in_hour"]])
        lines.append("|" + "|".join(v if v is not None else "—" for v in cells) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
