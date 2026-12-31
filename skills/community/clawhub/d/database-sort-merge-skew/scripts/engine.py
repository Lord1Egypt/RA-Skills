#!/usr/bin/env python3
"""归并连接重复键爆量核算。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "归并连接重复键爆量核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
ZERO = D("0")
ONE = D("1")
DECIMAL = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
# Only the rejection check uses Unicode digits and compatibility forms.
SIGN = r"[+\-\u2212\u2795\u2796]?"
NUMERIC_LIKE = re.compile(
    rf"{SIGN}(?:nan|inf(?:inity)?|(?:\d+(?:[.\u066b]\d*)?|[.\u066b]\d+)(?:e{SIGN}\d+)?)",
    re.IGNORECASE,
)


def token(raw):
    if not DECIMAL.fullmatch(raw):
        raise ValueError("仅接受普通十进制数")
    if len(raw) > 100:
        raise ValueError("数值最长 100 字符")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=token,
                      parse_float=token, parse_constant=token, object_pairs_hook=unique)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{field} 必须为十进制数")
    n = token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n.adjusted() >= 100 or n.as_tuple().exponent < -100:
        raise ValueError(f"{field} 数值越界")
    return n if n else ZERO


def quantity(value, field, positive=False):
    n = number(value, field)
    if n < (ONE if positive else ZERO) or n != n.to_integral_value():
        raise ValueError(f"{field} 必须为{'正' if positive else '非负'}整数")
    return n.quantize(ONE, rounding=ROUND_HALF_UP)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def key_value(value):
    if isinstance(value, str) and not DECIMAL.fullmatch(value):
        if (not value.strip() or value != value.strip()
                or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                       or c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff for c in value)
                or NUMERIC_LIKE.fullmatch(unicodedata.normalize("NFKC", value))):
            raise ValueError("文本键无效")
        return value
    return number(value, "key")


def runs(items, side):
    if not isinstance(items, list):
        raise ValueError(f"{side} 必须为数组")
    result = []
    for row in items:
        fields(row, "key count")
        key = key_value(row["key"])
        if result:
            prev = result[-1][0]
            if type(key) is not type(prev) or key <= prev:
                raise ValueError(f"{side} 键须同类型且严格递增，禁止重复")
        result.append((key, quantity(row["count"], "count", True)))
    return result


def label(key):
    if isinstance(key, D):
        return format(key.normalize(), "f")
    return key


def calculate(data):
    fields(data, "join_type left_runs right_runs left_nulls right_nulls row_bytes row_cap")
    mode = data["join_type"]
    if mode not in ("inner", "left"):
        raise ValueError("join_type 仅支持 inner 或 left")
    with localcontext() as ctx:
        # Three 100-digit factors plus at most 19 digits for the list length.
        ctx.prec = 340
        ctx.rounding = ROUND_HALF_UP
        left = runs(data["left_runs"], "left_runs")
        right = runs(data["right_runs"], "right_runs")
        if left and right and type(left[0][0]) is not type(right[0][0]):
            raise ValueError("左右键类型必须一致")
        ln = quantity(data["left_nulls"], "left_nulls")
        rn = quantity(data["right_nulls"], "right_nulls")
        cap = quantity(data["row_cap"], "row_cap")
        width = quantity(data["row_bytes"], "row_bytes", True)
        total = matched = unmatched = ZERO
        crossing = None
        j = 0
        for key, count in left:
            while j < len(right) and right[j][0] < key:
                j += 1
            if j < len(right) and right[j][0] == key:
                added = count * right[j][1]
                matched += added
                j += 1
            elif mode == "left":
                added = count
                unmatched += added
            else:
                continue
            total += added
            if crossing is None and total > cap:
                crossing = dict(key=label(key), added_rows=str(added), cumulative_rows=str(total))
        null_rows = ln if mode == "left" else ZERO
        total += null_rows
        if crossing is None and total > cap:
            crossing = dict(key=None, added_rows=str(null_rows), cumulative_rows=str(total))
        size = (total * width).quantize(ONE, rounding=ROUND_HALF_UP)
        return dict(policy=POLICY, disclaimer=NOTICE, join_type=mode,
                    left_nulls=str(ln), right_nulls=str(rn), row_cap=str(cap),
                    row_bytes=str(width), matched_rows=str(matched),
                    unmatched_left_rows=str(unmatched), null_rows=str(null_rows),
                    output_rows=str(total), output_bytes=str(size),
                    first_crossing=crossing, status="CRITICAL" if crossing else "OK")


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"连接方式 {r['join_type']}，行数上限 {r['row_cap']}（{r['policy']}）。",
             f"左、右 NULL 分别为 {r['left_nulls']}、{r['right_nulls']} 行。", "",
             "|匹配输出|未匹配左键输出|左 NULL 输出|总行数|每行字节|总字节|",
             "|---:|---:|---:|---:|---:|---:|",
             f"|{r['matched_rows']}|{r['unmatched_left_rows']}|{r['null_rows']}|"
             f"{r['output_rows']}|{r['row_bytes']}|{r['output_bytes']}|",
             "", f"## 核算结果 {r['status']}", ""]
    event = r["first_crossing"]
    if event:
        key = "左侧 NULL" if event["key"] is None else json.dumps(event["key"], ensure_ascii=False)
        lines += [f"首次超限键如下，本组增加 {event['added_rows']} 行，累计 {event['cumulative_rows']} 行。",
                  "", "    " + key]
    else:
        lines.append("未超过行数上限。")
    return "\n".join(lines)


def demo():
    return dict(join_type="left", left_runs=[dict(key="A", count=2), dict(key="B", count=3),
                                              dict(key="C", count=80)],
                right_runs=[dict(key="A", count=4), dict(key="C", count=50)],
                left_nulls=2, right_nulls=5, row_bytes=64, row_cap=1000)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
