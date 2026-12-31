#!/usr/bin/env python3
"""数据库位图回表页数估算。"""

import argparse
import json
import re
import sys
from decimal import (Decimal as D, DecimalException, ROUND_CEILING, ROUND_FLOOR,
                     ROUND_HALF_UP, localcontext)
from pathlib import Path

TITLE = "数据库位图回表页数估算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助估算，不代表实际执行计划或最终审计结论。"
ZERO, ONE = D(0), D(1)


def raw_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    return D(token)


def number(value, key, integral=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = raw_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 36 or n.as_tuple().exponent < -36:
        raise ValueError(f"{key} 须非负，整数和小数部分各最多 36 位")
    if integral and n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    return n if n else ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须为 {names}")


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


class NeedPrecision(ArithmeticError):
    """当前区间跨过成本或展示舍入的分界点。"""


def touch_bounds(q, rows, down, up):
    # 逐次平方并向外舍入。即使 q ** rows 下溢，也保留正的上界。
    low = high = ONE
    for bit in bin(int(rows))[2:]:
        low = down.multiply(low, low)
        high = up.multiply(high, high)
        if bit == "1":
            low = down.multiply(low, q)
            high = up.multiply(high, q)
    return down.subtract(ONE, high), up.subtract(ONE, low)


def scaled(bounds, factor, down, up):
    return down.multiply(bounds[0], factor), up.multiply(bounds[1], factor)


def rounded(low, high):
    unit = D("0.000000000001")
    result = low.quantize(unit, rounding=ROUND_HALF_UP)
    # 不等的端点均为严格界。所有 12 位舍入中点都可精确表示，
    # 因此上界本身落在中点时，应按中点左侧的值判断。
    if low != high and high.next_minus().quantize(unit, rounding=ROUND_HALF_UP) != result:
        raise NeedPrecision
    return plain(result)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 192
        ctx.rounding = ROUND_HALF_UP
        while True:
            try:
                return estimate(data, ctx)
            except NeedPrecision:
                ctx.prec *= 2


def estimate(data, ctx):
    fields(data, "groups p page_bytes sequential_cost random_cost")
    groups = data["groups"]
    if not isinstance(groups, list) or not 1 <= len(groups) <= 10000:
        raise ValueError("groups 需要 1 至 10000 组")
    p = number(data["p"], "p")
    size = number(data["page_bytes"], "page_bytes", True)
    seq = number(data["sequential_cost"], "sequential_cost")
    rand = number(data["random_cost"], "random_cost")
    if p > ONE or not size:
        raise ValueError("p 须在 [0,1]，page_bytes 须为正")

    down, up = ctx.copy(), ctx.copy()
    down.rounding, up.rounding = ROUND_FLOOR, ROUND_CEILING
    q = ONE - p
    seen = set()
    details = []
    total = ZERO
    touched = (ZERO, ZERO)
    for group in groups:
        fields(group, "id page_count rows_per_page")
        gid = group["id"]
        if not isinstance(gid, str) or not re.fullmatch(r"[\w.-]{1,64}", gid) or gid in seen:
            raise ValueError("分组 id 无效或重复")
        seen.add(gid)
        count = number(group["page_count"], "page_count", True)
        rows = number(group["rows_per_page"], "rows_per_page", True)
        prob = touch_bounds(q, rows, down, up)
        expected = scaled(prob, count, down, up)
        total += count
        touched = (down.add(touched[0], expected[0]), up.add(touched[1], expected[1]))
        details.append(dict(id=gid, page_count=plain(count), rows_per_page=plain(rows),
                            touch_probability=rounded(*prob), expected_pages=rounded(*expected)))

    fetch = scaled(touched, rand, down, up)
    scan = total * seq
    # 非负量的加法和正数乘法保留严格界，乘零则两端归零。
    # 全扫成本在输入范围内精确。仅当回表区间收敛到该值才判平。
    low, high = fetch
    if low < scan < high:
        raise NeedPrecision
    cheaper = low < scan
    alerts = []
    if high > scan:
        alerts.append(dict(level="CRITICAL", code="FETCH_MORE_EXPENSIVE",
                           message="随机回表成本高于全表顺序扫描。"))
    elif not cheaper:
        alerts.append(dict(level="WARNING", code="SCAN_TIE", message="成本相等，优先全扫。"))
    return dict(policy=POLICY, disclaimer=NOTICE, p=plain(p), page_bytes=plain(size),
                sequential_cost=plain(seq), random_cost=plain(rand), groups=details,
                total_pages=plain(total), expected_pages=rounded(*touched),
                expected_bytes=rounded(*scaled(touched, size, down, up)), random_fetch_cost=rounded(*fetch),
                full_scan_cost=rounded(scan, scan), recommended_path="bitmap" if cheaper else "scan",
                alerts=alerts)


def build_demo_data():
    return dict(groups=[dict(id="sparse", page_count=200, rows_per_page=2),
                        dict(id="dense", page_count=800, rows_per_page=32)],
                p="0.05", page_bytes=8192, sequential_cost=1, random_cost=4)


def render_markdown(r):
    path = "位图回表" if r["recommended_path"] == "bitmap" else "全表顺序扫描"
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"告警规则为{r['policy']}。",
             "", f"## 建议路径：{path}", "",
             f"随机回表成本 {r['random_fetch_cost']}，全扫成本 {r['full_scan_cost']}。",
             f"共 {r['total_pages']} 页，预计触及 {r['expected_pages']} 页，"
             f"读取 {r['expected_bytes']} 字节。", "", "## 分组估算", "",
             f"独立行命中概率 {r['p']}，每页 {r['page_bytes']} 字节，"
             f"每页顺序读成本 {r['sequential_cost']}，随机读成本 {r['random_cost']}。",
             "", "|分组|页数|每页行数|触页概率|预计触页数|", "|---|---:|---:|---:|---:|"]
    for g in r["groups"]:
        lines.append(f"|`{g['id']}`|{g['page_count']}|{g['rows_per_page']}|"
                     f"{g['touch_probability']}|{g['expected_pages']}|")
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=raw_number,
                      parse_int=raw_number, parse_constant=raw_number,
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
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
