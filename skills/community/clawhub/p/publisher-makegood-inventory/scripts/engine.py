#!/usr/bin/env python3
"""保量广告补投库存与赔付核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "保量广告补投库存与赔付核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或赔付决定。"
FIELDS = {"guaranteed_views", "valid_views", "credit_per_slot", "slot_ids", "refund_cpm"}
ZERO = D("0")


def plain_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅支持普通十进制数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_int=plain_number, parse_float=plain_number,
                      parse_constant=plain_number, object_pairs_hook=unique_object)


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值或十进制字符串")
    n = plain_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须是非负有限数")
    if key == "credit_per_slot" and not n:
        raise ValueError("credit_per_slot 必须大于零")
    if key != "refund_cpm":
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须为整数")
        n = n.to_integral_value()
    return n if n else ZERO


def inventory(ids, seen):
    if not isinstance(ids, list):
        raise ValueError("slot_ids 必须为数组")
    for sid in ids:
        if (not isinstance(sid, str) or not sid or sid.strip() != sid
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in sid)):
            raise ValueError("广告位 ID 必须是无首尾空白及控制字符的非空字符串")
        if sid in seen:
            raise ValueError("广告位 ID 重复或跨订单共享")
        seen.add(sid)
    return sorted(ids)


def settle(row, seen):
    if not isinstance(row, dict) or row.keys() != FIELDS:
        raise ValueError("订单字段须为 " + ", ".join(sorted(FIELDS)))
    ids = inventory(row["slot_ids"], seen)
    guaranteed = number(row, "guaranteed_views")
    valid = number(row, "valid_views")
    credit = number(row, "credit_per_slot")
    cpm = number(row, "refund_cpm")
    available = D(len(ids))
    with localcontext() as ctx:
        # 留足乘积、千次换算及分位进位所需的精度。
        ctx.prec = max(50, sum(len(v.as_tuple().digits) + abs(v.as_tuple().exponent)
                               for v in (guaranteed, valid, credit, cpm, available)) + 8)
        ctx.rounding = ROUND_HALF_UP
        gap = max(guaranteed - valid, ZERO)
        whole, remainder = divmod(gap, credit)
        needed = whole + (D(1) if remainder else ZERO)
        used = min(available, needed)
        covered = used * credit
        remaining = max(gap - covered, ZERO)
        excess = max(covered - gap, ZERO)
        refund = (remaining * cpm / D("1000")).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        status = "CRITICAL" if remaining else "WARNING" if excess else "OK"
        return dict(guaranteed_views=int(guaranteed), valid_views=int(valid),
                    credit_per_slot=int(credit), refund_cpm=format(cpm, "f"),
                    gap_views=int(gap), available_slots=int(available), needed_slots=int(needed),
                    used_slots=int(used), used_slot_ids=ids[:int(used)], credited_views=int(covered),
                    remaining_views=int(remaining), excess_views=int(excess),
                    refund=format(refund, "f"), status=status)


def calculate(data):
    rows = data if isinstance(data, list) else [data]
    if not rows:
        raise ValueError("订单数组不能为空")
    seen = set()
    return dict(policy=POLICY, disclaimer=NOTICE, results=[settle(row, seen) for row in rows])


def demo():
    return [
        dict(guaranteed_views=10000, valid_views=8000, credit_per_slot=1000,
             slot_ids=["B", "A"], refund_cpm="12.50"),
        dict(guaranteed_views=10000, valid_views=9600, credit_per_slot=1000,
             slot_ids=["C"], refund_cpm="12.50"),
        dict(guaranteed_views=10000, valid_views=7500, credit_per_slot=1000,
             slot_ids=["D", "E"], refund_cpm="12.50"),
    ]


def integer_text(value):
    # Decimal 的定点格式保留全部数字，不依赖解释器的 int 转字符串位数限制。
    return format(D(value), "f")


def render_json(value, indent=""):
    # 整数直接写为数字，键名和字符串仍由标准库转义。
    if type(value) is int:
        return integer_text(value)
    child = indent + "  "
    if isinstance(value, dict) and value:
        left, right = "{", "}"
        items = (json.dumps(k, ensure_ascii=False) + ": " + render_json(v, child)
                 for k, v in value.items())
    elif isinstance(value, list) and value:
        left, right = "[", "]"
        items = (render_json(v, child) for v in value)
    else:
        return json.dumps(value, ensure_ascii=False)
    return left + "\n" + (",\n".join(child + item for item in items)) + "\n" + indent + right


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["policy"], "", report["disclaimer"]]
    for index, row in enumerate(report["results"], 1):
        r = {k: integer_text(v) if type(v) is int else v for k, v in row.items()}
        lines.extend(["", f"## 订单 {index} · {r['status']}", "",
                      f"保量 {r['guaranteed_views']} 次，有效 {r['valid_views']} 次，"
                      f"缺口 {r['gap_views']} 次。每位抵扣 {r['credit_per_slot']} 次。",
                      "", "|可用位|所需位|使用位|抵扣次数|超额次数|剩余缺口|赔付 CPM（元）|赔付（元）|",
                      "|---:|---:|---:|---:|---:|---:|---:|---:|",
                      f"|{r['available_slots']}|{r['needed_slots']}|{r['used_slots']}|"
                      f"{r['credited_views']}|{r['excess_views']}|{r['remaining_views']}|"
                      f"{r['refund_cpm']}|{r['refund']}|", "", "已用广告位 ID", ""])
        lines.extend("    " + sid for sid in r["used_slot_ids"] or ["（无）"])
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
    parser.add_argument("--strict-exit", action="store_true", help="存在 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        output = render_json(report) if args.format == "json" else render_markdown(report)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    critical = any(r["status"] == "CRITICAL" for r in report["results"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
