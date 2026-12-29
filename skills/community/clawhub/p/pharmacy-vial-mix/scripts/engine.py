#!/usr/bin/env python3
"""药房单次配发整瓶成本优化。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "药房单次配发整瓶成本优化"
ZERO = D("0")
ONE = D("1")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作成本核算辅助工具，不构成最终审核或用药建议。整瓶余量全部弃置，不共享。"


def numeric_token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅支持普通十进制数，整数部分最多 30 位，小数最多 12 位")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{key} 超出数值范围")
        n = value
    else:
        n = numeric_token(str(value))
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 必须为正" if positive else f"{key} 不能为负")
    return n or ZERO


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                   or unicodedata.category(c) in {"Zl", "Zp", "Cs", "Cf"} for c in value)):
        raise ValueError("标识须为非空字符串，不能含控制字符或首尾空白")
    return value


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def validate(data):
    fields(data, "approved_mg vials")
    target = number(data["approved_mg"], "approved_mg", positive=True)
    if not isinstance(data["vials"], list) or not 1 <= len(data["vials"]) <= 64:
        raise ValueError("vials 须为含 1 至 64 项的数组")
    rows = {}
    products = set()
    for row in data["vials"]:
        fields(row, "id product_id mg_per_vial stock unit_price")
        key = identifier(row["id"])
        if key in rows:
            raise ValueError("规格 ID 重复")
        products.add(identifier(row["product_id"]))
        stock = number(row["stock"], "stock")
        if stock != stock.to_integral_value():
            raise ValueError("stock 须为整数")
        rows[key] = (number(row["mg_per_vial"], "mg_per_vial", positive=True),
                     stock, number(row["unit_price"], "unit_price"))
    if len(products) != 1:
        raise ValueError("禁止混合产品")
    return target, products.pop(), dict(sorted(rows.items()))


def needed(amount, strength):
    return amount // strength + (ONE if amount % strength else ZERO)


def optimize(target, rows):
    # 每个未达标总量仅保留最小 (成本, 瓶数向量)。达标后加瓶不会改善结果。
    states = {ZERO: (ZERO, (ZERO,) * len(rows))}
    best = None
    active = [i for i, (_, stock, _) in enumerate(rows) if stock]
    active.sort(key=lambda i: min(rows[i][1], needed(target, rows[i][0])))
    for i in active:
        strength, stock, price = rows[i]
        remaining = min(stock, needed(target, strength))
        block = ONE
        while remaining:
            # 二进制拆包，每包只用一次。最后一种规格只需补齐缺口。
            last = i == active[-1]
            size = min(block, remaining)
            previous = states
            states = {} if last else previous.copy()
            for mg, (cost, vector) in previous.items():
                count = needed(target - mg, strength) if last else size
                if count > remaining:
                    continue
                total = mg + strength * count
                expense = cost + price * count
                counts = vector[:i] + (vector[i] + count,) + vector[i + 1:]
                if total >= target:
                    candidate = (expense, total - target, counts)
                    if best is None or candidate < best:
                        best = candidate
                elif total not in states or (expense, counts) < states[total]:
                    states[total] = (expense, counts)
                    if len(states) > 100000:
                        raise ValueError("背包表超过 100000 个状态，请缩小输入规模")
            if last:
                break
            remaining -= size
            block += block
    return best


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def calculate(data):
    with localcontext() as ctx:
        # 两个 30 位整数部分相乘，另留 12 位小数及 64 项求和余量。
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        target, product, rows = validate(data)
        available = sum((mg * stock for mg, stock, _ in rows.values()), ZERO)
        result = dict(product_id=product, approved_mg=plain(target), available_mg=plain(available),
                      shortage_mg=plain(max(ZERO, target - available)), plan=None, alerts=[])
        if available < target:
            result["alerts"].append(dict(level="CRITICAL", code="SHORTAGE", message="库存不足，无法整瓶覆盖"))
        else:
            cost, waste, counts = optimize(target, list(rows.values()))
            result["plan"] = dict(counts=dict(zip(rows, map(plain, counts))),
                                  total_mg=plain(target + waste), discarded_mg=plain(waste),
                                  total_cost=plain(cost))
        return result


def demo():
    vials = [dict(id="A", product_id="P", mg_per_vial=50, stock=2, unit_price="32.50"),
             dict(id="B", product_id="P", mg_per_vial=80, stock=1, unit_price="47")]
    return [dict(approved_mg=120, vials=vials), dict(approved_mg=190, vials=vials)]


def markdown_id(text, *, cell=False):
    # GFM 表格先拆列，再解析行内代码。标题中的竖线无需转义。
    if cell:
        text = text.replace("|", r"\|")
    fence = "`" * (1 + max((len(run) for run in re.findall(r"`+", text)), default=0))
    # 两端各垫一个空格，防止标识首尾的反引号与定界符合并。
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    code = f"{fence}{pad}{text}{pad}{fence}"
    if "  " in text:
        return f'<span style="white-space: pre-wrap">{code}</span>'
    return code


def markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"未确认政策参数均为{report['policy']}。"]
    for i, r in enumerate(report["results"], 1):
        lines += ["", f"## 场景 {i} · 产品 {markdown_id(r['product_id'])}", "",
                  f"核准 {r['approved_mg']} mg，库存共 {r['available_mg']} mg。", ""]
        p = r["plan"]
        if p is None:
            a = r["alerts"][0]
            lines.append(f"**{a['level']}** {a['code']}　{a['message']}，缺口 {r['shortage_mg']} mg。")
        else:
            lines += [f"整瓶总量 {p['total_mg']} mg，弃置 {p['discarded_mg']} mg，"
                      f"总成本 {p['total_cost']} 元。", "", "|规格 ID|瓶数|", "|---|---:|"]
            lines.extend(f"|{markdown_id(k, cell=True)}|{v}|" for k, v in p["counts"].items())
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="两个独立脱敏场景")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="缺货时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            cases = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            cases = [decode(raw.decode("utf-8-sig"))]
        report = dict(policy=POLICY, disclaimer=NOTICE, results=[calculate(case) for case in cases])
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(r["alerts"] for r in report["results"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
