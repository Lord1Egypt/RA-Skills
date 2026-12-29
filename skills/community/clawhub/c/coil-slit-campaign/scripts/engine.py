#!/usr/bin/env python3
"""卷材分条刀组排样测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "卷材分条刀组排样测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排样辅助工具，不构成最终审核或生产指令。"
ZERO = D(0)
ONE = D(1)
LIMIT = D("1000000")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要普通十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数无效")
        token = format(value, "f")
    else:
        token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅支持整数部分至多30位、小数部分至多12位的普通十进制数")
    n = D(token)
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(raw):
    return json.loads(raw, parse_float=number, parse_int=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须恰含字段 {names}")


def identifier(value, seen):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value) or value in seen:
        raise ValueError("标识无效或重复")
    seen.add(value)
    return value


def width(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def optimize(rows, available, kerf):
    # For equal totals, more copies of the first differing ID put the
    # expanded sorted ID sequence earlier. No sequence expansion is needed.
    best = None
    counts = [ZERO] * len(rows)

    def visit(i, total, sale):
        nonlocal best
        if i == len(rows):
            if total:
                rank = (sale, -total, tuple(counts))
                if best is None or rank > best:
                    best = rank
            return
        _, size, low, high = rows[i]
        count = low
        while count <= high:
            new_total = total + count
            new_sale = sale + size * count
            if new_total and new_sale + (new_total - ONE) * kerf > available:
                break
            counts[i] = count
            visit(i + 1, new_total, new_sale)
            count += ONE

    visit(0, ZERO, ZERO)
    if best is None:
        return None
    sale, negative_total, selected = best
    knives = -negative_total - ONE
    loss = knives * kerf
    return dict(counts={row[0]: int(n) for row, n in zip(rows, selected)},
                strip_count=int(-negative_total), knives=int(knives),
                saleable_width=width(sale), kerf_loss=width(loss),
                remaining_width=width(available - sale - loss))


def campaign(item, seen, budget):
    fields(item, "id coil_width left_trim right_trim kerf strips")
    key = identifier(item["id"], seen)
    coil, left, right, kerf = (number(item[k]) for k in
                               ("coil_width", "left_trim", "right_trim", "kerf"))
    if coil <= ZERO or min(left, right) < ZERO:
        raise ValueError("卷宽须为正，修边量须非负")
    strips = item["strips"]
    if not isinstance(strips, list) or not 1 <= len(strips) <= 32:
        raise ValueError("每组须有 1 至 32 种条料")
    rows, ids, combinations = [], set(), ONE
    for strip in strips:
        fields(strip, "id width min_count max_count")
        name = identifier(strip["id"], ids)
        size, low, high = (number(strip[k]) for k in ("width", "min_count", "max_count"))
        if size <= ZERO or not ZERO <= low <= high or any(
                n != n.to_integral_value() for n in (low, high)):
            raise ValueError("条宽须为正，数量上下限须为有序非负整数")
        combinations *= high - low + ONE
        if combinations > budget:
            raise ValueError("全批候选组合超过 1000000")
        rows.append((name, size, low, high))

    available = coil - left - right
    result = dict(id=key, available_width=width(available), plan=None, alerts=[])
    if kerf < ZERO:
        result["alerts"].append(dict(level="CRITICAL", code="NEGATIVE_KERF",
                                     message="刀缝为负，停止本组测算。"))
    else:
        result["plan"] = optimize(sorted(rows), available, kerf)
        if result["plan"] is None:
            result["alerts"].append(dict(level="CRITICAL", code="NO_FEASIBLE_CUT",
                                         message="修边及刀缝扣除后无可行非空排样。"))
    return result, budget - combinations


def calculate(data):
    fields(data, "campaigns")
    items = data["campaigns"]
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError("须提供 1 至 100 组排样")
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        results, seen, budget = [], set(), LIMIT
        for item in items:
            result, budget = campaign(item, seen, budget)
            results.append(result)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, campaigns=results)


def demo():
    strips = [dict(id="A", width=300, min_count=0, max_count=4),
              dict(id="B", width=195, min_count=0, max_count=5)]
    return dict(campaigns=[dict(id=name, coil_width=coil, left_trim=5,
                                right_trim=5, kerf=gap, strips=strips)
                           for name, coil, gap in (("正常", 1010, "0.5"),
                                                   ("刀缝异常", 1010, -1),
                                                   ("余卷不足", 200, 0))])


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数状态为{POLICY}。宽度单位为毫米，刀数仅计内部间隙。"]
    for item in report["campaigns"]:
        lines += ["", f"## `{item['id']}`", "", f"修边后净宽 {item['available_width']}。", ""]
        for a in item["alerts"]:
            lines.append(f"- **{a['level']}** `{a['code']}` {a['message']}")
        p = item["plan"]
        if p:
            lines += [f"可售宽 {p['saleable_width']}，共 {p['strip_count']} 条，"
                      f"内部 {p['knives']} 刀，刀缝损耗 {p['kerf_loss']}，余宽 {p['remaining_width']}。",
                      "", "|条料标识|条数|", "|---|---:|"]
            lines.extend(f"|`{key}`|{count}|" for key, count in p["counts"].items())
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重异常返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(c["alerts"] for c in report["campaigns"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())

