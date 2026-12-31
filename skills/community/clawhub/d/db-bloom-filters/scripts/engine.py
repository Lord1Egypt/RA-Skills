#!/usr/bin/env python3
"""分层布隆过滤器内存分配。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分层布隆过滤器内存分配"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供容量规划辅助参考，估算值不代表实测结果，不构成最终审计结论。"
ZERO, ONE = D(0), D(1)
LIMIT = D("1000000000000000000000000")


def token(raw):
    if len(raw) > 64 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("只接受普通十进制数，最长 64 字符")
    return D(raw)


def count(value, key, minimum=0, maximum=LIMIT):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为整数")
    n = token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or not minimum <= n <= maximum or n != n.to_integral_value():
        raise ValueError(f"{key} 必须为 {minimum} 至 {maximum} 的整数")
    return D(int(n))


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def validate(data):
    fields(data, "block_bits budget_blocks tables")
    bits = count(data["block_bits"], "block_bits", 1)
    budget = int(count(data["budget_blocks"], "budget_blocks", 0, 2048))
    rows = data["tables"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("tables 需要 1 至 128 条记录")
    if D(len(rows)) * D(budget) ** 2 > D(12000000):
        raise ValueError("表数乘预算块数平方超过计算上限")
    tables = {}
    for row in rows:
        fields(row, "table_id keys absent_lookups hashes")
        name = row["table_id"]
        if (not isinstance(name, str) or not 1 <= len(name) <= 128 or name != name.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in name)):
            raise ValueError("table_id 无效")
        if name in tables:
            raise ValueError("table_id 重复")
        tables[name] = (count(row["keys"], "keys", 1),
                        count(row["absent_lookups"], "absent_lookups"),
                        count(row["hashes"], "hashes", 1, 128))
    return bits, budget, sorted(tables.items())


def probability(keys, hashes, bits):
    if not bits:
        return ONE
    return (ONE - (-hashes * keys / bits).exp()) ** hashes


def allocate(tables, bits, budget):
    # 从末表向前求各后缀的最小误读数。当前表从多到少试分，平局保留首次选择。
    choices = {}
    best = None
    for name, (keys, volume, hashes) in reversed(tables):
        costs = [volume * probability(keys, hashes, bits * i) if volume else ZERO
                 for i in range(budget + 1)]
        if best is None:
            best = costs
            continue
        current, picks = [], []
        for total in range(budget + 1):
            minimum, pick = costs[total] + best[0], total
            for i in range(total - 1, -1, -1):
                candidate = costs[i] + best[total - i]
                if candidate < minimum:
                    minimum, pick = candidate, i
            current.append(minimum)
            picks.append(pick)
        choices[name] = picks
        best = current
    remaining = budget
    for name, params in tables:
        blocks = choices[name][remaining] if name in choices else remaining
        yield name, params, blocks
        remaining -= blocks


def display(value):
    rounded = value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext(Context(prec=100, rounding=ROUND_HALF_UP)):
        bits, budget, tables = validate(data)
        rows, alerts = [], []
        baseline = total = ZERO
        for name, (keys, volume, hashes), blocks in allocate(tables, bits, budget):
            size = bits * blocks
            p = probability(keys, hashes, size)
            reads = volume * p
            baseline += volume
            total += reads
            rows.append(dict(table_id=name, keys=int(keys), absent_lookups=int(volume),
                             hashes=int(hashes), blocks=blocks, bits=int(size),
                             false_positive_rate=display(p), false_reads=display(reads),
                             saved_reads=display(volume - reads)))
            if volume and not blocks:
                alerts.append(dict(level="CRITICAL", table_id=name, code="NO_FILTER"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, block_bits=int(bits),
                    budget_blocks=budget, baseline_reads=int(baseline), false_reads=display(total),
                    saved_reads=display(baseline - total), allocation=rows, alerts=alerts)


def cell(name):
    return re.sub(r"([\\|`*_<>\[\]&~])", r"\\\1", name)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"每块 {r['block_bits']} 位，共 {r['budget_blocks']} 块。",
             f"无过滤器误读 {r['baseline_reads']} 次，分配后预计误读 {r['false_reads']} 次，"
             f"节省 {r['saved_reads']} 次。", "", "## 分配明细", "",
             "|表 ID|键数|缺失查询|哈希次数|块数|位数|误报率|预计误读|节省误读|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["allocation"]:
        lines.append("|" + "|".join(cell(v) if k == "table_id" else str(v)
                                    for k, v in row.items()) + "|")
    lines += ["", f"## 风险提示（{POLICY}）", ""]
    for alert in r["alerts"]:
        lines.append(f"- **CRITICAL** NO_FILTER　{cell(alert['table_id'])} 有缺失查询但未分到块。")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(block_bits=8192, budget_blocks=3, tables=[
        dict(table_id="L0", keys=1200, absent_lookups=40000, hashes=5),
        dict(table_id="L1", keys=2500, absent_lookups=18000, hashes=4),
        dict(table_id="L2", keys=8000, absent_lookups=50, hashes=6)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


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
        data = build_demo_data() if args.demo else load_data(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
