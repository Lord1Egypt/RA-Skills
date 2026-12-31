#!/usr/bin/env python3
"""过程游程随机性精确检验。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "过程游程随机性精确检验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作过程监测辅助工具，不构成最终审计结论。"
MAX_ROWS = 1000


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise ValueError("需要十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -128 <= value.as_tuple().exponent <= 0:
            raise ValueError("无效十进制数")
        token = format(value, "f")
    else:
        token = str(value)
    if len(token) > 128 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受长度不超过 128 的普通十进制数")
    result = Decimal(token)
    return result if result else Decimal(0)


def parse_fraction(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=number, parse_float=parse_fraction,
                      parse_constant=number, object_pairs_hook=unique_object)


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def compositions(size):
    """Counts by number of nonempty runs of a single sign."""
    ways = [0, 1]
    for _ in range(1, size):
        # Extend the last run or put a separator before the new sign.
        ways.append(1)
        for k in range(len(ways) - 2, 1, -1):
            ways[k] += ways[k - 1]
    return ways + [0]


def distribution(positive, negative):
    pos, neg = compositions(positive), compositions(negative)
    counts = {}
    for k in range(1, min(positive, negative) + 1):
        # Even runs allow either starting sign. Odd runs repeat it at the end.
        counts[2 * k] = 2 * pos[k] * neg[k]
        odd = pos[k + 1] * neg[k] + pos[k] * neg[k + 1]
        if odd:
            counts[2 * k + 1] = odd
    return counts


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"median", "cutoff", "measurements"}:
        raise ValueError("须且仅须提供 median、cutoff、measurements")
    median, cutoff = number(data["median"]), number(data["cutoff"])
    if not 0 < cutoff < 1:
        raise ValueError("cutoff 须严格介于 0 与 1 之间")
    rows = data["measurements"]
    if not isinstance(rows, list) or not 2 <= len(rows) <= MAX_ROWS:
        raise ValueError(f"measurements 须为 2 至 {MAX_ROWS} 项的数组")
    seen = set()
    signs = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", "value"}:
            raise ValueError(f"第 {index} 项须且仅须提供 id、value")
        key = row["id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 64
                or key.strip() != key or not key.isprintable() or key in seen):
            raise ValueError(f"第 {index} 项 id 无效或重复")
        seen.add(key)
        value = number(row["value"])
        if value != median:
            signs.append("+" if value > median else "-")
    positive = signs.count("+")
    negative = len(signs) - positive
    if not positive or not negative:
        raise ValueError("剔除平值后须同时有正号和负号")
    runs = 1 + sum(a != b for a, b in zip(signs, signs[1:]))
    counts = distribution(positive, negative)
    lower = sum(n for r, n in counts.items() if r <= runs)
    total = sum(counts.values())
    with localcontext() as ctx:
        # Enough digits for an exact cutoff product and safe rounding of the ratio.
        ctx.prec = len(str(total)) + 160
        ctx.rounding = ROUND_HALF_UP
        critical = Decimal(lower) <= cutoff * Decimal(total)
        probability = (Decimal(lower) / Decimal(total)).quantize(
            Decimal("0.00000001"), rounding=ROUND_HALF_UP)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                median=plain(median), cutoff=plain(cutoff), ties=len(rows) - len(signs),
                signs="".join(signs), positive=positive, negative=negative, runs=runs,
                distribution=[dict(runs=r, count=n) for r, n in counts.items()],
                lower_count=lower, total_count=total, p_value=format(probability, "f"),
                status="CRITICAL" if critical else "OK",
                message="游程偏少，提示聚集，建议复核。" if critical else "未触发聚集预警。")


def build_demo_data():
    values = ["9.8", "9.7", "10", "9.9", "9.6", "10.1", "10.3", "10.2", "10.4"]
    return dict(median="10", cutoff="0.05",
                measurements=[dict(id=f"M{i}", value=v) for i, v in enumerate(values, 1)])


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"**{r['status']}**　{r['message']}", "",
             f"参考中位数 {r['median']}，下尾阈值 {r['cutoff']}（{r['policy']}）。",
             f"剔除平值 {r['ties']} 个，符号序列 `{r['signs']}`。",
             f"正号 {r['positive']} 个，负号 {r['negative']} 个，游程数 {r['runs']}。",
             "", f"下尾概率 P(R ≤ {r['runs']}) = {r['lower_count']} / "
             f"{r['total_count']} ≈ {r['p_value']}。按精确分数判定。", "",
             "## 游程分布", "", "|游程数|排列数|", "|---:|---:|"]
    lines.extend(f"|{item['runs']}|{item['count']}|" for item in r["distribution"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="聚集预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        detail = str(exc) if type(exc) is ValueError else "请检查文件、编码和 JSON 结构"
        print(f"[ERROR] 输入无效，{detail}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
