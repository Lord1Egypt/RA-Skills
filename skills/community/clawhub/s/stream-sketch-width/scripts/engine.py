#!/usr/bin/env python3
"""流式频数草图误差预算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "流式频数草图误差预算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论。仅计计数器数组，不含运行时开销。"
NUMBERS = ("stream_mass", "error_limit", "failure_probability", "counter_bytes",
           "memory_ceiling_bytes")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    token = str(value)
    if isinstance(value, D) and value.is_finite() and -128 <= value.as_tuple().exponent <= 0:
        token = format(value, "f")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,127})(?:\.[0-9]{1,128})?", token):
        raise ValueError("须用普通十进制，整数和小数部分各最多 128 位")
    n = D(token)
    return n if n else D(0)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=number,
                      parse_float=number, parse_constant=number, object_pairs_hook=unique_object)


def dimensions(mass, error, probability):
    # 用相邻可表示值包围每步结果，防止接近整数时误取上界。
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        while True:
            e = D(1).exp()
            depth = -probability.ln()
            low = ((e.next_minus() * mass).next_minus() / error).next_minus()
            high = ((e.next_plus() * mass).next_plus() / error).next_plus()
            if not mass:
                low = high = D(0)
            w1, w2, d1, d2 = (v.to_integral_value(rounding=ROUND_CEILING)
                              for v in (low, high, depth.next_minus(), depth.next_plus()))
            if w1 == w2 and d1 == d2:
                return w1, d1
            ctx.prec *= 2


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("顶层仅允许 scenarios")
    items = data["scenarios"]
    if not isinstance(items, list) or not items:
        raise ValueError("scenarios 须为非空数组")
    seen = set()
    rows = []
    with localcontext() as ctx:
        # 宽度最多 257 位，深度最多 3 位，每个计数器字节数最多 128 位。
        ctx.prec = 400
        ctx.rounding = ROUND_HALF_UP
        for i, item in enumerate(items, 1):
            if not isinstance(item, dict) or set(item) != {"id", *NUMBERS}:
                raise ValueError(f"方案 {i} 字段缺失或多余")
            key = item["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.\-\u4e00-\u9fff]{1,64}", key):
                raise ValueError(f"方案 {i} 的 id 无效")
            if key in seen:
                raise ValueError(f"方案 {i} 的 id 重复")
            seen.add(key)
            values = {}
            for field in NUMBERS:
                try:
                    values[field] = number(item[field])
                except ValueError as exc:
                    raise ValueError(f"方案 {i} 的 {field} 无效，{exc}") from exc
            mass, error, probability, size, ceiling = (values[k] for k in NUMBERS)
            if mass < 0 or error <= 0 or not 0 < probability < 1:
                raise ValueError(f"方案 {i} 要求流总量非负、误差限为正、失败概率在开区间 (0,1)")
            if size <= 0 or ceiling < 0 or any(n != n.to_integral_value() for n in (size, ceiling)):
                raise ValueError(f"方案 {i} 要求计数器字节为正整数、内存上限为非负整数")
            width, depth = dimensions(mass, error, probability)
            storage = (width * depth * size).quantize(D(1), rounding=ROUND_HALF_UP)
            values.update(width=width, depth=depth, storage_bytes=storage,
                          remaining_bytes=ceiling - storage)
            rows.append(dict(id=key, **{k: plain(v) for k, v in values.items()},
                             status="CRITICAL" if storage > ceiling else "OK"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=rows)


def build_demo_data():
    base = dict(stream_mass=1000000, error_limit=1000, failure_probability="0.01",
                counter_bytes=4)
    return {"scenarios": [dict(base, id="常规", memory_ceiling_bytes=65536),
                          dict(base, id="紧缩", memory_ceiling_bytes=49152)]}


def render_markdown(report):
    lines = [f"# {report['title']}", "", f"误差限、失败概率和内存上限均为{report['policy']}。",
             report["disclaimer"], "", "## 计数器预算", "",
             "|方案|流总量|误差限|失败概率|单个字节|宽度|深度|占用字节|上限字节|剩余字节|状态|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["results"]:
        lines.append("|`{id}`|{stream_mass}|{error_limit}|{failure_probability}|{counter_bytes}|"
                     "{width}|{depth}|{storage_bytes}|{memory_ceiling_bytes}|{remaining_bytes}|"
                     "{status}|".format(**row))
    lines.extend(["", "剩余字节为负表示超出预算，绝对值为缺口。"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_data(args.input))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
