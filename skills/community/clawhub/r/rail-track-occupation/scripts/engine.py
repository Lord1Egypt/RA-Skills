#!/usr/bin/env python3
"""到发线最少股道与冲突核算。"""

import argparse
import heapq
import itertools
import json
import re
import string
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "到发线最少股道与冲突核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或行车调度指令。"
ZERO = D(0)


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -30:
            raise ValueError(f"{key} 超出十进制范围")
        token = format(value, "f")
    else:
        token = str(value)
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,30})?", token):
        raise ValueError(f"{key} 仅接受普通十进制，整数和小数部分各最多 30 位")
    result = D(token)
    if result < ZERO:
        raise ValueError(f"{key} 不能为负")
    return result or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_input(raw):
    # Validate raw tokens before Decimal can erase exponent notation.
    return json.loads(raw, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def minute(value):
    rounded = value.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def occupations(trains):
    if not isinstance(trains, list) or not trains:
        raise ValueError("trains 必须为非空数组")
    seen = set()
    for row in trains:
        fields(row, "id arrival departure buffer_before buffer_after")
        name = row["id"]
        if (not isinstance(name, str) or not name or name != name.strip()
                or not name.isprintable() or name in seen):
            raise ValueError("车次 id 须为唯一、可打印且首尾无空白的非空字符串")
        seen.add(name)
        arrival = number(row["arrival"], "arrival")
        departure = number(row["departure"], "departure")
        if departure < arrival:
            raise ValueError("departure 不得早于 arrival")
        start = arrival - number(row["buffer_before"], "buffer_before")
        end = departure + number(row["buffer_after"], "buffer_after")
        yield start, name, end


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 68
        ctx.rounding = ROUND_HALF_UP
        fields(data, "available_tracks trains")
        capacity = number(data["available_tracks"], "available_tracks")
        if capacity != capacity.to_integral_value():
            raise ValueError("available_tracks 必须为整数")
        active, free, rows = [], [], []
        minimum = ZERO
        first = None
        for start, group in itertools.groupby(sorted(occupations(data["trains"])), key=lambda x: x[0]):
            while active and active[0][0] <= start:
                _, track, _ = heapq.heappop(active)
                heapq.heappush(free, track)
            for _, name, end in group:
                track = None
                if start < end:
                    if free:
                        track = heapq.heappop(free)
                    else:
                        minimum += D(1)
                        track = minimum
                    heapq.heappush(active, (end, track, name))
                rows.append(dict(id=name, start=minute(start), end=minute(end),
                                 track=int(track) if track is not None else None))
            if first is None and D(len(active)) > capacity:
                first = dict(minute=minute(start), count=len(active),
                             train_ids=sorted(item[2] for item in active))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    available_tracks=int(capacity), minimum_tracks=int(minimum),
                    status="CRITICAL" if first else "OK", first_overload=first,
                    assignments=rows)


def escape(name):
    return "".join(("\\" + c) if c in string.punctuation else c for c in name)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"可用股道与前后缓冲均为{POLICY}。",
             "", f"**{report['status']}**　可用 {report['available_tracks']} 股，"
             f"最少需要 {report['minimum_tracks']} 股。"]
    event = report["first_overload"]
    if event:
        summary = f"首次超限在第 {event['minute']} 分钟，同时占用 {event['count']} 列"
        ids = event["train_ids"]
        if any("、" in name for name in ids):
            lines += ["", summary + "。", ""]
            lines.extend(f"- {escape(name)}" for name in ids)
        else:
            names = "、".join(map(escape, ids))
            lines += ["", f"{summary}（{names}）。"]
    else:
        lines += ["", "无超限。"]
    lines += ["", "## 股道分配", "", "占用左闭右开，分钟显示至多六位小数。超出可用编号的股道为虚拟需求。",
              "", "|车次|开始（分）|结束（分）|股道|", "|---|---:|---:|---:|"]
    for row in report["assignments"]:
        lines.append(f"|{escape(row['id'])}|{row['start']}|{row['end']}|{row['track'] or '空区间'}|")
    return "\n".join(lines)


def demo():
    return dict(available_tracks=2, trains=[
        dict(id="A", arrival=480, departure=488, buffer_before=2, buffer_after=2),
        dict(id="B", arrival=485, departure=495, buffer_before=1, buffer_after=1),
        dict(id="C", arrival=492, departure=500, buffer_before=2, buffer_after=1),
        dict(id="D", arrival=495, departure=505, buffer_before=2, buffer_after=2),
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
