#!/usr/bin/env python3
"""哈希连接分区溢写量测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "哈希连接分区溢写量测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不作为最终审计结论。"
ZERO = D("0")
ONE = D("1")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", token):
        raise ValueError("须用普通十进制，整数部分最多 30 位，小数部分最多 12 位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n.adjusted() >= 30 or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 超出数值范围")
    if key == "expansion":
        if n < ONE:
            raise ValueError("expansion 须至少为 1")
    elif n < ZERO or n != n.to_integral_value():
        raise ValueError(f"{key} 须为非负整数")
    return n if n else ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def partitions(rows, build):
    if not isinstance(rows, list):
        raise ValueError("build 和 probe 须为数组")
    result = {}
    for row in rows:
        fields(row, "id bytes priority" if build else "id bytes")
        pid = row["id"]
        if not isinstance(pid, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", pid):
            raise ValueError("分区 ID 格式无效")
        if pid in result:
            raise ValueError("同侧分区 ID 重复")
        size = number(row["bytes"], "bytes")
        result[pid] = (size, number(row["priority"], "priority")) if build else size
    return result


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    fields(data, "build probe expansion memory_bytes")
    build = partitions(data["build"], True)
    probe = partitions(data["probe"], False)
    if not build and not probe:
        raise ValueError("至少需要一个分区")
    factor = number(data["expansion"], "expansion")
    memory = number(data["memory_bytes"], "memory_bytes")
    with localcontext() as ctx:
        # Two 30-digit operands, up to 24 fractional places and room for sums.
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        remaining = memory
        build_write = probe_write = ZERO
        rows, alerts = [], []
        for pid in sorted(build, key=lambda k: build[k][1]):
            if pid not in probe:
                alerts.append(dict(level="CRITICAL", code="MISSING_PROBE", id=pid))
                continue
            size, priority = build[pid]
            footprint = size * factor
            keep = footprint <= remaining
            if keep:
                remaining -= footprint
                write = ZERO
            else:
                build_write += size
                probe_write += probe[pid]
                write = size + probe[pid]
                alerts.append(dict(level="WARNING", code="SPILL", id=pid))
            rows.append(dict(id=pid, priority=plain(priority), build_bytes=plain(size),
                             probe_bytes=plain(probe[pid]), footprint_exact=plain(footprint),
                             footprint_bytes=plain(footprint.quantize(ONE, rounding=ROUND_HALF_UP)),
                             action="RETAIN" if keep else "SPILL", remaining_bytes=plain(remaining),
                             write_bytes=plain(write), reread_bytes=plain(write)))
        for pid in probe:
            if pid not in build:
                alerts.append(dict(level="CRITICAL", code="MISSING_BUILD", id=pid))
        total = build_write + probe_write
        return dict(policy=POLICY, disclaimer=NOTICE, expansion=plain(factor),
                    memory_bytes=plain(memory), used_bytes=plain(memory - remaining),
                    remaining_bytes=plain(remaining), build_write_bytes=plain(build_write),
                    probe_write_bytes=plain(probe_write), write_bytes=plain(total),
                    reread_bytes=plain(total), io_bytes=plain(total + total),
                    partitions=rows, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数均为{r['policy']}。内存 {r['memory_bytes']} 字节，构建膨胀倍数 {r['expansion']}。",
             "", "## 配对分区汇总（字节）", "",
             f"驻留占用 {r['used_bytes']}，剩余 {r['remaining_bytes']}。",
             f"构建侧写入 {r['build_write_bytes']}，探测侧写入 {r['probe_write_bytes']}。",
             f"写入 {r['write_bytes']}，重读 {r['reread_bytes']}，总 I/O **{r['io_bytes']}**。",
             "", "## 分区明细（字节）", "",
             "|ID|优先级|构建|探测|膨胀精确值|膨胀取整|决策|剩余|写入|重读|",
             "|---|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for p in r["partitions"]:
        action = "驻留" if p["action"] == "RETAIN" else "溢写"
        lines.append(f"|`{p['id']}`|{p['priority']}|{p['build_bytes']}|{p['probe_bytes']}|"
                     f"{p['footprint_exact']}|{p['footprint_bytes']}|{action}|"
                     f"{p['remaining_bytes']}|{p['write_bytes']}|{p['reread_bytes']}|")
    lines += ["", "## 风险提示", ""]
    reasons = {"MISSING_BUILD": "缺构建侧，已排除", "MISSING_PROBE": "缺探测侧，已排除",
               "SPILL": "剩余内存不足，两侧溢写"}
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} `{a['id']}` {reasons[a['code']]}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(memory_bytes=8000000, expansion="1.25",
                build=[dict(id="P1", bytes=4800000, priority=1),
                       dict(id="P2", bytes=3200000, priority=2),
                       dict(id="P3", bytes=1600000, priority=3)],
                probe=[dict(id="P1", bytes=9500000), dict(id="P2", bytes=7200000),
                       dict(id="P3", bytes=2400000), dict(id="P4", bytes=800000)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="未配对时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
            parse_float=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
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
