#!/usr/bin/env python3
"""虚机热迁移脏页收敛测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "虚机热迁移脏页收敛测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或迁移保证。"
FIELDS = {"id", "memory_bytes", "transfer_bps", "dirty_bps", "stop_budget_s", "round_cap"}
PLAIN = r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?"
QUANTUM = D("0.000000000001")
REASONS = {"FIT": "停机时间符合预算", "CAP": "达到轮次上限，停机超预算",
           "STALLED": "脏页未减少，停机超预算"}


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(PLAIN, token):
        raise ValueError("仅接受普通十进制数，整数最多 24 位，小数最多 12 位")
    value = D(token)
    return value if value else D(0)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 24 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 数值无效")
        value = format(value, "f")
    n = parse_number(str(value))
    if n < 0 or (key in ("memory_bytes", "transfer_bps") and not n):
        raise ValueError(f"{key} 超出允许范围")
    if key in ("memory_bytes", "round_cap") and n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数")
    if key == "round_cap" and n > 256:
        raise ValueError("round_cap 最大为 256")
    return n


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def display(n):
    rounded = n.quantize(QUANTUM, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def simulate(row):
    memory = number(row["memory_bytes"], "memory_bytes")
    bandwidth = number(row["transfer_bps"], "transfer_bps")
    dirty = number(row["dirty_bps"], "dirty_bps")
    budget = number(row["stop_budget_s"], "stop_budget_s")
    cap = number(row["round_cap"], "round_cap")

    # 每轮最多增加 36 位有效数字。保留共同分母，避免循环小数影响等号判断。
    with localcontext() as ctx:
        ctx.prec = 128 + 36 * int(cap)
        ctx.rounding = ROUND_HALF_UP
        remaining, copied, denominator = memory, D(0), D(1)
        rounds = D(0)
        while remaining > budget * bandwidth * denominator and rounds < cap:
            # 本轮秒数为 remaining / (denominator * bandwidth)。
            copied = (copied + remaining) * bandwidth
            denominator *= bandwidth
            remaining = min(memory * denominator, remaining * dirty)
            rounds += 1
        fits = remaining <= budget * bandwidth * denominator
        stalled = rounds > 0 and dirty >= bandwidth
        reason = "FIT" if fits else "STALLED" if stalled else "CAP"
        return dict(id=row["id"], stop_budget_s=display(budget), round_cap=int(cap),
                    rounds=int(rounds), remaining_bytes=display(remaining / denominator),
                    total_transferred_bytes=display((copied + remaining) / denominator),
                    final_pause_s=display(remaining / (denominator * bandwidth)),
                    stalled=stalled, reason=reason, level="OK" if fits else "CRITICAL")


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("顶层仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("scenarios 需要 1 至 100 条记录")
    seen = set()
    results = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("场景字段缺失或多余")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("场景 id 格式无效")
        if key in seen:
            raise ValueError("场景 id 重复")
        seen.add(key)
        results.append(simulate(row))
    return dict(policy=POLICY, disclaimer=NOTICE, results=results)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"停机预算与预拷贝轮次上限均为{report['policy']}。", "",
             "|场景|预算（秒）|预拷贝轮次/上限|停机复制字节|总传输字节|最终暂停（秒）|等级|原因|",
             "|---|---:|---:|---:|---:|---:|---|---|"]
    for r in report["results"]:
        lines.append("|`{id}`|{stop_budget_s}|{rounds}/{round_cap}|{remaining_bytes}|"
                     "{total_transferred_bytes}|{final_pause_s}|{level}|{message}|".format(
                         **r, message=REASONS[r["reason"]]))
    return "\n".join(lines)


def build_demo_data():
    base = dict(memory_bytes=8589934592, transfer_bps=1073741824,
                dirty_bps=268435456, stop_budget_s="0.125", round_cap=6)
    return dict(scenarios=[dict(base, id="vm-a"), dict(base, id="vm-b", round_cap=2),
                           dict(base, id="vm-c", dirty_bps=1073741824)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(r["level"] == "CRITICAL" for r in report["results"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
