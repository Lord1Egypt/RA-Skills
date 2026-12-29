#!/usr/bin/env python3
"""张量长度分桶与填充开销优化。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "张量长度分桶与填充开销优化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作分桶规划辅助工具，不构成最终审计结论或性能保证。"
ZERO = D("0")


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return D(token)


def invalid_constant(token):
    raise ValueError("不接受非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=invalid_constant, object_pairs_hook=unique_object)


def integer(value, key, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为整数")
    # Full-string ASCII allowlist also excludes controls and line separators.
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if not n.is_finite() or n.as_tuple().exponent > 0 or n != n.to_integral_value():
        raise ValueError(f"{key} 必须为有限整数")
    if n < ZERO or (not allow_zero and n == ZERO):
        raise ValueError(f"{key} 须为" + ("非负整数" if allow_zero else "正整数"))
    return n.to_integral_value(rounding=ROUND_HALF_UP) if n else ZERO


def validate(data):
    if not isinstance(data, dict) or not {"counts", "k"} <= data.keys() <= {
            "counts", "k", "max_padding"}:
        raise ValueError("必填 counts、k，仅可选 max_padding")
    k = integer(data["k"], "k")
    limit = integer(data["max_padding"], "max_padding", True) if "max_padding" in data else None
    if not isinstance(data["counts"], list) or not data["counts"]:
        raise ValueError("counts 须为非空数组")
    counts = {}
    for row in data["counts"]:
        if not isinstance(row, dict) or row.keys() != {"length", "count"}:
            raise ValueError("每行须且仅含 length、count")
        length = integer(row["length"], "length")
        if length in counts:
            raise ValueError("length 重复")
        counts[length] = integer(row["count"], "count")
    return sorted(counts.items()), k, limit


def optimal_cuts(n, groups, cost):
    """Return exclusive prefix ends, excluding the final end."""
    if groups == n:
        return tuple(range(1, n))
    if groups == 1:
        return ()
    # Positive counts and distinct lengths make every additional split beneficial.
    # Leave at least one length for each remaining bucket.
    width = n - groups + 1
    previous = {j: (cost(0, j), ()) for j in range(1, width + 1)}
    for g in range(2, groups + 1):
        current = {}
        ends = (n,) if g == groups else range(g, width + g)
        for j in ends:
            # Compare the entire cut vector on ties, not just its last index.
            best = None
            for i in range(g - 1, j):
                subtotal, cuts = previous[i]
                total = subtotal + cost(i, j)
                if best is None or total <= best[0]:
                    candidate = (total, cuts + (i,))
                    if best is None or candidate < best:
                        best = candidate
            current[j] = best
        previous = current
    return previous[n][1]


def calculate(data):
    rows, k, limit = validate(data)
    n = len(rows)
    with localcontext() as ctx:
        # Every intermediate total is bounded by n * max_count * max_length.
        length_digits = rows[-1][0].adjusted() + 1
        count_digits = max(count.adjusted() for _, count in rows) + 1
        ctx.prec = max(34, length_digits + count_digits + len(str(n)))
        # A p-digit integer can have adjusted exponent p - 1, even with exact precision.
        ctx.Emax = max(ctx.Emax, ctx.prec - 1)
        ctx.rounding = ROUND_HALF_UP
        counts, tokens = [ZERO], [ZERO]
        for length, count in rows:
            counts.append(counts[-1] + count)
            tokens.append(tokens[-1] + count * length)

        def cost(i, j):
            return (counts[j] - counts[i]) * rows[j - 1][0] - (tokens[j] - tokens[i])

        ends = optimal_cuts(n, int(min(k, D(n))), cost)
        buckets = []
        i = 0
        for j in ends + (n,):
            buckets.append(dict(min_length=rows[i][0], max_length=rows[j - 1][0],
                                count=counts[j] - counts[i], actual_tokens=tokens[j] - tokens[i],
                                padding=cost(i, j)))
            i = j
        baseline = cost(0, n)
        padding = sum((b["padding"] for b in buckets), ZERO)
        status = "OK"
        if limit is not None:
            if padding > limit:
                status = "CRITICAL"
            elif padding == limit:
                status = "WARNING"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    k=k, max_padding=limit, actual_tokens=tokens[n],
                    one_bucket_padding=baseline, min_padding=padding,
                    savings=baseline - padding, cuts=[rows[j - 1][0] for j in ends],
                    buckets=buckets)


def build_demo_data():
    return {"counts": [{"length": 128, "count": 8}, {"length": 32, "count": 20},
                       {"length": 48, "count": 12}, {"length": 160, "count": 4}],
            "k": 2, "max_padding": 500}


def render_markdown(r):
    budget = r["max_padding"] if r["max_padding"] is not None else "未设置"
    cuts = "、".join(map(str, r["cuts"])) or "无"
    reason = {"OK": "未设置预算或低于预算", "WARNING": "恰好用完预算",
              "CRITICAL": "最优填充量仍超过预算"}[r["status"]]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"桶数上限 {r['k']}，填充预算 {budget}（{r['policy']}）。",
             f"**{r['status']}**　{reason}。", "", "## 优化结果", "",
             f"实际词元 {r['actual_tokens']}，单桶填充 {r['one_bucket_padding']}，"
             f"最少填充 {r['min_padding']}，节省 {r['savings']} 个词元。",
             f"切点（左桶最大长度）为 {cuts}。", "", "## 分桶明细", "",
             "|最短长度|填充至|序列数|实际词元|填充词元|", "|---:|---:|---:|---:|---:|"]
    for b in r["buckets"]:
        lines.append("|{min_length}|{max_length}|{count}|{actual_tokens}|{padding}|".format(**b))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超预算时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
