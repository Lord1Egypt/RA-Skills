#!/usr/bin/env python3
"""纠删码条带容量与重建读取量。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "纠删码条带容量与重建读取量"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或实际恢复保证。"
ZERO, ONE = D(0), D(1)


def plain_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return token


def reject_constant(token):
    raise ValueError("禁止非有限数")


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def load_json(text):
    return json.loads(text, parse_int=plain_token, parse_float=plain_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def integer(value, key, minimum=ZERO):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为整数")
    # Full ASCII allowlist also excludes controls, whitespace and line separators.
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,100}(?:[.]0+)?", token):
        raise ValueError(f"{key} 必须为普通十进制整数，整数部分最多 100 位")
    number = D(token)
    if number < minimum:
        raise ValueError(f"{key} 不得小于 {minimum}")
    return number.quantize(ONE, rounding=ROUND_HALF_UP) if number else ZERO


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象须且仅须包含 {required}")


def calculate(data):
    fields(data, "object_bytes k m b failures")
    if not isinstance(data["failures"], list):
        raise ValueError("failures 必须为数组")
    with localcontext() as ctx:
        # Three 100-digit factors plus carry fit even before simplifying bounds.
        ctx.prec = 310
        ctx.rounding = ROUND_HALF_UP
        size, k, m, b = (integer(data[key], key, ONE)
                         for key in ("object_bytes", "k", "m", "b"))
        payload = k * b
        stripes = (size - ONE) // payload + ONE
        charge = (k + m) * b
        rows = {}
        recoverable = lost = ZERO
        for failure in data["failures"]:
            fields(failure, "stripe lost_shards")
            stripe = integer(failure["stripe"], "stripe")
            if stripe >= stripes or stripe in rows:
                raise ValueError("条带编号越界或重复")
            shards = failure["lost_shards"]
            if not isinstance(shards, list) or not shards:
                raise ValueError("lost_shards 必须为非空数组")
            ids = set()
            for value in shards:
                shard = integer(value, "lost_shards")
                if shard >= k + m or shard in ids:
                    raise ValueError("条带内分片编号越界或重复")
                ids.add(shard)
            count = D(len(ids))
            failed = count > m
            if failed:
                lost += ONE
            else:
                recoverable += ONE
            rows[stripe] = dict(stripe=stripe, lost_shards=sorted(ids), lost_count=count,
                                status="CRITICAL" if failed else "WARNING",
                                read_bytes=None if failed else payload)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    status="CRITICAL" if lost else "WARNING" if recoverable else "OK",
                    object_bytes=size, k=k, m=m, b=b, stripe_count=stripes,
                    stripe_data_bytes=payload, stripe_charge_bytes=charge,
                    padding_bytes=stripes * payload - size, parity_bytes=stripes * m * b,
                    charged_bytes=stripes * charge, recoverable_stripes=recoverable,
                    unrecoverable_stripes=lost, rebuild_read_bytes=recoverable * payload,
                    failures=[rows[key] for key in sorted(rows)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"**{r['status']}**　容错参数为{POLICY}。{NOTICE}",
             "", "## 容量核算（字节）", "",
             f"对象 {r['object_bytes']}，k={r['k']}，m={r['m']}，b={r['b']}，"
             f"共 {r['stripe_count']} 条带。", "",
             "|每条数据容量|每条计费容量|填充|校验|总计费容量|",
             "|---:|---:|---:|---:|---:|",
             f"|{r['stripe_data_bytes']}|{r['stripe_charge_bytes']}|{r['padding_bytes']}|"
             f"{r['parity_bytes']}|{r['charged_bytes']}|", "",
             "## 重建读取量", "",
             f"可重建受损条带 {r['recoverable_stripes']}，合计读取 {r['rebuild_read_bytes']} 字节。"
             f"超出容错上限的条带 {r['unrecoverable_stripes']}，无法重建，不计入读取量。"]
    if r["failures"]:
        lines += ["", "|条带编号|丢失分片编号|丢失数|状态|读取字节|", "|---:|---|---:|---|---:|"]
        for row in r["failures"]:
            ids = ", ".join(map(str, row["lost_shards"]))
            read = row["read_bytes"] if row["read_bytes"] is not None else "不可重建"
            lines.append(f"|{row['stripe']}|{ids}|{row['lost_count']}|{row['status']}|{read}|")
    else:
        lines.append("未报告分片丢失。")
    return "\n".join(lines)


def demo():
    return dict(object_bytes=15000000, k=4, m=2, b=1048576,
                failures=[dict(stripe=0, lost_shards=[4]),
                          dict(stripe=2, lost_shards=[0, 5]),
                          dict(stripe=3, lost_shards=[0, 1, 2])])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
