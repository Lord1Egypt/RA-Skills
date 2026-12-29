#!/usr/bin/env python3
"""数据库外排序临时读写量测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据库外排序临时读写量测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作容量规划辅助工具，不构成最终审计结论。"
ZERO, ONE, TWO, THREE = map(D, "0123")
FIELDS = ("N", "B", "page_bytes", "io_quota_bytes")


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_number,
                      parse_float=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


def count(value, key, minimum):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为整数")
    n = parse_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < minimum or n != n.to_integral_value():
        raise ValueError(f"{key} 须为不小于 {minimum} 的整数")
    return n.to_integral_value().copy_abs()


def ceil_div(total, capacity):
    groups, remainder = divmod(total, capacity)
    return groups + ONE if remainder else groups


def estimate(row, job_id):
    n, b, size, quota = (count(row[k], k, low)
                         for k, low in zip(FIELDS, (ZERO, THREE, ONE, ZERO)))
    with localcontext() as ctx:
        # Integral inputs: levels <= N, so 2 * N * size * levels fits this many digits.
        n_digits = n.adjusted() + 1
        ctx.prec = max(34, b.adjusted() + 1, quota.adjusted() + 1,
                       2 * n_digits + (size.adjusted() + 1) + 1)
        ctx.Emax = max(ctx.Emax, ctx.prec - 1)
        ctx.rounding = ROUND_HALF_UP
        fan_in = b - ONE
        initial = runs = ceil_div(n, b)
        volume = n * size if n > b else ZERO
        levels = ZERO
        passes = []
        while runs > ONE:
            groups = ceil_div(runs, fan_in)
            levels += ONE
            passes.append(dict(level=levels, input_runs=runs, groups=groups,
                               singleton_copy=runs % fan_in == ONE,
                               read_bytes=volume, write_bytes=volume if groups > ONE else ZERO))
            runs = groups
        per_direction = volume * levels
        total = TWO * per_direction
        return dict(id=job_id, N=n, B=b, page_bytes=size, io_quota_bytes=quota,
                    initial_runs=initial, initial_write_bytes=volume,
                    fan_in=fan_in, merge_levels=levels, passes=passes,
                    temp_read_bytes=per_direction, temp_write_bytes=per_direction,
                    temp_io_bytes=total, remaining_bytes=quota - total,
                    status="CRITICAL" if total > quota else "OK")


def calculate(data):
    batch = isinstance(data, dict) and set(data) == {"jobs"}
    rows = data["jobs"] if batch else [data]
    if not isinstance(rows, list) or not rows:
        raise ValueError("jobs 须为非空数组")
    results = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"id"} != set(FIELDS):
            raise ValueError("任务须包含 N、B、page_bytes、io_quota_bytes，仅允许附加 id")
        job_id = row.get("id", None if batch else "single")
        if not isinstance(job_id, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,64}", job_id):
            raise ValueError("id 须为 1 至 64 位英文字母、数字或连字符")
        if job_id in seen:
            raise ValueError("任务 id 重复")
        seen.add(job_id)
        results.append(estimate(row, job_id))
    critical = any(r["status"] == "CRITICAL" for r in results)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                status="CRITICAL" if critical else "OK", jobs=results)


def build_demo_data():
    return {"jobs": [
        dict(id="A", N=64, B=64, page_bytes=8192, io_quota_bytes=0),
        dict(id="B", N=4096, B=64, page_bytes=8192, io_quota_bytes=100000000),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"总体判定 **{report['status']}**。配额为{POLICY}。",
             NOTICE, "", "单段组照常复制。末层流式输出，原表读取和最终输出不计入临时读写。"]
    for r in report["jobs"]:
        lines += ["", f"## 任务 {r['id']} · {r['status']}", "",
                  f"数据 {r['N']} 页，缓冲 {r['B']} 页，每页 {r['page_bytes']} 字节。"
                  f"初始 {r['initial_runs']} 段，归并路数上限 {r['fan_in']}，共 {r['merge_levels']} 层。",
                  "", f"临时读 {r['temp_read_bytes']} 字节，临时写 {r['temp_write_bytes']} 字节，"
                  f"合计 **{r['temp_io_bytes']} 字节**。配额 {r['io_quota_bytes']} 字节，"
                  f"余额 {r['remaining_bytes']} 字节。"]
        if not r["passes"]:
            lines += ["", "数据可全部放入缓冲区，无临时读写。"]
            continue
        lines += ["", f"初始写入 {r['initial_write_bytes']} 字节。", "",
                  "|层|输入段|组数|复制单段|临时读（字节）|临时写（字节）|",
                  "|---:|---:|---:|:---:|---:|---:|"]
        for p in r["passes"]:
            copied = "是" if p["singleton_copy"] else "否"
            lines.append(f"|{p['level']}|{p['input_runs']}|{p['groups']}|{copied}|"
                         f"{p['read_bytes']}|{p['write_bytes']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超配额时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
