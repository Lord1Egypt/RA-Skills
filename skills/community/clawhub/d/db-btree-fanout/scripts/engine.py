#!/usr/bin/env python3
"""数据库索引树层高测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据库索引树层高测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作容量规划辅助工具，不构成最终审计结论。"
SIZES = ("page_bytes", "leaf_header_bytes", "internal_header_bytes",
         "key_bytes", "pointer_bytes", "row_locator_bytes", "row_count")
FIELDS = {*SIZES, "id", "fill_fraction"}
ONE = D(1)
TWO = D(2)


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?", raw):
        raise ValueError("仅支持整数部分和小数部分各最多 40 位的普通十进制数")
    return raw


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    n = D(token(raw))
    if key == "fill_fraction":
        if not 0 < n <= ONE:
            raise ValueError("fill_fraction 须在 (0,1] 内")
        return n
    low = D(0) if key in ("row_count", "leaf_header_bytes", "internal_header_bytes") else ONE
    if n < low or n != n.to_integral_value():
        raise ValueError(f"{key} 须为不小于 {low} 的整数")
    return abs(n.quantize(ONE, rounding=ROUND_HALF_UP))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    # 保留数字词法，同时区分数字与字符串 ID。
    def decimal_token(raw_number):
        return D(token(raw_number))

    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def ceil_pages(count, capacity):
    quotient, remainder = divmod(count, capacity)
    return quotient + ONE if remainder else quotient


def estimate(row):
    v = {k: number(row[k], k) for k in SIZES}
    fill = number(row["fill_fraction"], "fill_fraction")
    page, key, ptr = v["page_bytes"], v["key_bytes"], v["pointer_bytes"]

    def usable(header):
        if header >= page:
            raise ValueError("页头须小于页大小")
        return ((page - header) * fill) // ONE

    leaf = usable(v["leaf_header_bytes"])
    internal = usable(v["internal_header_bytes"])
    capacity = leaf // (key + v["row_locator_bytes"])
    fanout = ONE + (internal - ptr) // (key + ptr) if internal >= ptr else D(0)
    rows = v["row_count"]
    alerts = []
    result = dict(id=row["id"], row_count=int(rows), leaf_usable_bytes=int(leaf),
                  internal_usable_bytes=int(internal), leaf_capacity=int(capacity),
                  fanout=int(fanout), height=None, pages_by_level=[],
                  transitions=[], alerts=alerts)
    if not capacity:
        alerts.append(dict(level="CRITICAL", code="EMPTY_LEAF", message="叶页容不下一条记录"))
    if fanout < TWO:
        alerts.append(dict(level="CRITICAL", code="LOW_FANOUT", message="内部页扇出不足 2"))
    if alerts:
        return result
    if not rows:
        alerts.append(dict(level="WARNING", code="NO_ROWS", message="空索引按未分配页处理"))
        result["height"] = 0
        result["transitions"].append(dict(height=1, first_row=1))
        return result

    pages = ceil_pages(rows, capacity)
    height, limit = ONE, capacity
    while True:
        result["pages_by_level"].append(int(pages))
        result["transitions"].append(dict(height=int(height + ONE), first_row=int(limit + ONE)))
        if pages == ONE:
            break
        pages = ceil_pages(pages, fanout)
        height += ONE
        limit *= fanout
    result["height"] = int(height)
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("顶层仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("scenarios 须含 1 至 100 个方案")
    seen, results = set(), []
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or set(row) != FIELDS:
                raise ValueError("方案字段缺失或多余")
            name = row["id"]
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
                raise ValueError("方案 id 无效")
            if name in seen:
                raise ValueError("方案 id 重复")
            seen.add(name)
            results.append(estimate(row))
    critical = any(a["level"] == "CRITICAL" for r in results for a in r["alerts"])
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, critical=critical, results=results)


def build_demo_data():
    base = dict(page_bytes=8192, leaf_header_bytes=128, internal_header_bytes=64,
                fill_fraction="0.9", key_bytes=16, pointer_bytes=8,
                row_locator_bytes=8, row_count=500000)
    return dict(scenarios=[dict(base, id="常规"), dict(base, id="空表", row_count=0),
                           dict(base, id="超宽键", key_bytes=8192)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"参数状态为 {POLICY}。{NOTICE}"]
    for r in report["results"]:
        lines += ["", f"## 方案 {r['id']}（{r['row_count']} 行）", "",
                  "|叶页可用字节|内部页可用字节|叶容量（行）|扇出|",
                  "|---:|---:|---:|---:|",
                  f"|{r['leaf_usable_bytes']}|{r['internal_usable_bytes']}|{r['leaf_capacity']}|{r['fanout']}|", ""]
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
        if r["height"] is None:
            lines.append("\n结构冲突，无法测算层高。")
            continue
        pages = " → ".join(map(str, r["pages_by_level"])) or "无"
        lines += ["", f"层高 **{r['height']}**，各层页数（叶至根）为 {pages}。", "",
                  "|增至层高|首次达到的行数|", "|---:|---:|"]
        lines.extend(f"|{t['height']}|{t['first_row']}|" for t in r["transitions"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        reason = "无法读取输入文件" if isinstance(exc, (OSError, UnicodeError)) else str(exc)
        print(f"[ERROR] 输入无效，{reason}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
