#!/usr/bin/env python3
"""混线生产循环切换最优排序。"""
import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from functools import lru_cache
from pathlib import Path
from string import punctuation

TITLE = "混线生产循环切换最优排序"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排产辅助工具，不构成最终审计结论，清洗工艺与可行性须人工复核。"
ZERO = Decimal("0")


def minutes(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("分钟须为非负十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -100 <= value.as_tuple().exponent <= 0:
            raise ValueError("分钟精度或格式无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,100}(?:\.[0-9]{1,100})?", token):
        raise ValueError("分钟须用普通十进制，整数与小数各至多 100 位")
    number = Decimal(token)
    if number < ZERO:
        raise ValueError("分钟不能为负")
    return number or ZERO


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return minutes(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("产品 ID 须为非空字符串，禁止首尾空白、控制符、行段分隔符和孤立代理码")
    return value


def validate(data):
    required = {"products", "sequence", "arcs"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"limit_minutes"}:
        raise ValueError("必填 products、sequence、arcs，可选 limit_minutes")
    products = data["products"]
    if not isinstance(products, list) or not 1 <= len(products) <= 15:
        raise ValueError("products 须含 1 至 15 个产品")
    ids = sorted(identifier(p) for p in products)
    n = len(ids)
    index = {p: i for i, p in enumerate(ids)}
    if len(index) != n:
        raise ValueError("产品 ID 重复")
    seq = data["sequence"]
    if (not isinstance(seq, list) or len(seq) != n
            or sorted(identifier(p) for p in seq) != ids):
        raise ValueError("sequence 须为全部产品的完整排列")
    arcs = data["arcs"]
    if not isinstance(arcs, list) or len(arcs) != n * (n - 1):
        raise ValueError("arcs 须完整覆盖所有不同产品间的有向切换")
    cost = [[ZERO] * n for _ in ids]
    seen = set()
    for row in arcs:
        if not isinstance(row, dict) or row.keys() != {"from", "to", "minutes"}:
            raise ValueError("每条切换须含且仅含 from、to、minutes")
        a, b = identifier(row["from"]), identifier(row["to"])
        if a not in index or b not in index or a == b or (a, b) in seen:
            raise ValueError("切换端点未知、相同或有向切换重复")
        seen.add((a, b))
        cost[index[a]][index[b]] = minutes(row["minutes"])
    limit = minutes(data["limit_minutes"]) if "limit_minutes" in data else None
    return ids, [index[p] for p in seq], cost, limit


def optimize(cost):
    # 位 0 对应最小 ID，始终保留为回程终点。
    @lru_cache(maxsize=None)
    def best(i, mask):
        if not mask:
            return cost[i][0], 0
        choice = None
        remaining = mask
        while remaining:
            bit = remaining & -remaining
            j = bit.bit_length() - 1
            candidate = (cost[i][j] + best(j, mask ^ bit)[0], j)
            if choice is None or candidate < choice:
                choice = candidate
            remaining ^= bit
        return choice

    mask = (1 << len(cost)) - 2
    total = best(0, mask)[0]
    route = [0]
    while mask:
        j = best(route[-1], mask)[1]
        route.append(j)
        mask ^= 1 << j
    best.cache_clear()
    return total, route


def display(value):
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    ids, seq, cost, limit = validate(data)
    with localcontext() as ctx:
        # 100 位整数 + 100 位小数，另留 15 项求和进位。
        ctx.prec = 204
        ctx.rounding = ROUND_HALF_UP
        original = sum((cost[i][j] for i, j in zip(seq, seq[1:] + seq[:1])), ZERO)
        optimal, route = optimize(cost)
        alerts = []
        if limit is not None and original > limit:
            alerts.append(dict(level="CRITICAL", code="OVER_LIMIT",
                               message="原序列每轮清洗时间超过拟议上限。"))
        if original > optimal:
            alerts.append(dict(level="WARNING", code="SAVINGS",
                               message="调整循环顺序可缩短清洗时间。"))

        def closed(path):
            return [ids[i] for i in path + path[:1]]

        return dict(policy=POLICY, disclaimer=NOTICE, product_count=len(ids),
                    original_cycle=closed(seq), optimal_cycle=closed(route),
                    original_minutes=display(original), optimal_minutes=display(optimal),
                    savings_minutes=display(original - optimal),
                    limit_minutes=display(limit) if limit is not None else None,
                    alerts=alerts)


def build_demo_data():
    return dict(products=["C", "A", "B"], sequence=["C", "B", "A"], limit_minutes="20",
                arcs=[{"from": a, "to": b, "minutes": m} for a, b, m in (
                    ("A", "B", "4.5"), ("B", "C", 5), ("C", "A", 6),
                    ("A", "C", 9), ("C", "B", 8), ("B", "A", 7))])


def markdown_id(product):
    """保留字母和数字，转义 Markdown 标点，其余字符按 UTF-8 编码。"""
    parts = []
    for char in product:
        if char.isalnum():
            parts.append(char)
        elif char in punctuation and char != "%":
            parts.append("\\" + char)
        else:
            # 同时编码百分号，保证原始 ID 中的 %20 与空格可区分。
            parts.extend(f"%{byte:02X}" for byte in char.encode("utf-8"))
    return "".join(parts)


def render_markdown(r):
    def path(key):
        return " → ".join(map(markdown_id, r[key]))

    limit = r["limit_minutes"]
    original = path("original_cycle")
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"产品数 {r['product_count']}，原序列每轮上限（{r['policy']}）"
             + ("未设置" if limit is None else f"为 {limit} 分钟"), "",
             "## 每轮清洗时间（含回程）", "",
             f"- 原序列（{r['original_minutes']} 分钟） {original}",
             f"- 最优序列（{r['optimal_minutes']} 分钟） {path('optimal_cycle')}",
             f"- 节省 {r['savings_minutes']} 分钟", ""]
    if "%" in original:
        lines.extend(["路径中 %20 表示空格，%25 表示百分号。按 UTF-8 解码一次即可还原 ID。", ""])
    lines.extend(["## 提示", "", "比较使用未舍入值，分钟显示至多两位小数。", ""])
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL"
                                        for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
