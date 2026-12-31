#!/usr/bin/env python3
"""分块量化权重存储核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分块量化权重存储核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作存储估算辅助工具，不构成最终审计结论。"
ZERO, ONE, BYTE = D(0), D(1), D(8)
SIZES = ("rows", "cols", "block_width", "bit_depth", "metadata_bytes", "row_alignment")
METRICS = ("useful_bits", "tail_padding_bits", "packing_padding_bits",
           "alignment_padding_bits", "padding_bits", "metadata_bytes_total", "total_bytes")
DEMO = {
    "budget_bytes": 600000,
    "layers": [
        dict(id="投影层", rows=1024, cols=1024, block_width=32, bit_depth=4,
             metadata_bytes=2, row_alignment=64),
        dict(id="输出层", rows=128, cols=513, block_width=31, bit_depth=3,
             metadata_bytes=2, row_alignment=64),
    ],
}


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,64}(?:\.0+)?", token):
        raise ValueError("仅接受普通十进制整数，整数部分最多 64 位")
    return D(token.partition(".")[0]) or ZERO


def count(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为整数")
    n = parse_number(str(value))
    if n < ZERO or (not n and key not in ("metadata_bytes", "budget_bytes")):
        raise ValueError(f"{key} 超出允许范围")
    return n


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 对象字段重复")
        obj[key] = value
    return obj


def read_json(raw):
    return json.loads(raw, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def ceil_div(value, unit):
    return (value + unit - ONE) // unit


def layer_metrics(layer):
    rows, cols, width, depth, meta, align = (count(layer[k], k) for k in SIZES)
    blocks = ceil_div(cols, width)
    payload = ceil_div(width * depth, BYTE)
    block = payload + meta
    raw = blocks * block
    stride = ceil_div(raw, align) * align
    tail = rows * (blocks * width - cols) * depth
    packing = rows * blocks * (payload * BYTE - width * depth)
    alignment = rows * (stride - raw) * BYTE
    return dict(id=layer["id"], blocks_per_row=blocks, payload_bytes_per_block=payload,
                block_bytes=block, raw_row_bytes=raw, row_stride_bytes=stride,
                useful_bits=rows * cols * depth, tail_padding_bits=tail,
                packing_padding_bits=packing, alignment_padding_bits=alignment,
                padding_bits=tail + packing + alignment,
                metadata_bytes_total=rows * blocks * meta, total_bytes=rows * stride)


def calculate(data):
    if not isinstance(data, dict) or set(data) - {"layers", "budget_bytes"}:
        raise ValueError("顶层必须为对象，仅允许 layers 和 budget_bytes")
    layers = data.get("layers")
    if not isinstance(layers, list) or not layers:
        raise ValueError("layers 必须为非空数组")
    with localcontext() as ctx:
        # Three 64-digit factors plus headroom for unit conversions and summation.
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        budget = count(data["budget_bytes"], "budget_bytes") if "budget_bytes" in data else None
        seen = set()
        results = []
        totals = dict.fromkeys(METRICS, ZERO)
        for layer in layers:
            if not isinstance(layer, dict) or set(layer) != {"id", *SIZES}:
                raise ValueError("层字段缺失或多余")
            name = layer["id"]
            if (not isinstance(name, str) or not name or name != name.strip()
                    or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", name)):
                raise ValueError("层 id 无效")
            if name in seen:
                raise ValueError("层 id 重复")
            seen.add(name)
            result = layer_metrics(layer)
            results.append(result)
            for key in totals:
                totals[key] += result[key]
        size = totals["total_bytes"]
        status = "OK"
        if budget is not None:
            if size > budget:
                status = "CRITICAL"
            elif size == budget:
                status = "WARN"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    budget_bytes=budget, layers=results, totals=totals)


def render_markdown(report):
    budget = report["budget_bytes"]
    limit = "未设置" if budget is None else f"{budget} 字节"
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"总预算（{POLICY}）{limit}，核算状态 **{report['status']}**。",
             "", "## 分层布局", "",
             "|层|每行块数|块载荷 B|含元数据块 B|对齐前行长 B|行跨度 B|层占用 B|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    breakdown = ["", "## 位数与开销", "",
                 "|层|有效位|尾块补位|整字节补位|行对齐补位|总补位|元数据 B|总占用 B|",
                 "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["layers"]:
        name = re.sub(r"[^\w\u4e00-\u9fff ]", lambda m: f"&#{ord(m[0])};", row["id"])
        lines.append(f"|{name}|{row['blocks_per_row']}|{row['payload_bytes_per_block']}|"
                     f"{row['block_bytes']}|{row['raw_row_bytes']}|{row['row_stride_bytes']}|"
                     f"{row['total_bytes']}|")
        breakdown.append(f"|{name}|" + "|".join(str(row[k]) for k in METRICS) + "|")
    breakdown.append("|**合计**|" + "|".join(str(report["totals"][k]) for k in METRICS) + "|")
    return "\n".join(lines + breakdown)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("命令参数无效，请使用 --help 查看用法")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        data = DEMO if args.demo else read_json(args.input.read_text(encoding="utf-8"))
        report = calculate(data)
        print(render_markdown(report) if args.format == "md" else
              json.dumps(report, default=str, ensure_ascii=False, indent=2))
        return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0
    except (OSError, UnicodeError):
        print("输入错误：无法读写文件或编码无效", file=sys.stderr)
    except (DecimalException, RecursionError):
        print("输入错误：数值或嵌套深度超限", file=sys.stderr)
    except ValueError as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
