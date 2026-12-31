#!/usr/bin/env python3
"""张量并行分片补齐开销核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "张量并行分片补齐开销核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。"
SIZES = ("rows", "columns", "device_count", "tile_multiple")
REQUIRED = {*SIZES, "split_axis", "bytes_per_element"}
OPTIONAL = {"device_ids", "max_extra_bytes"}
ZERO, ONE = D(0), D(1)


def number(value, key="JSON", *, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if isinstance(value, D) and value.is_finite() and -32 <= value.as_tuple().exponent <= 0:
        raw = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,32}(?:\.[0-9]{1,32})?", raw):
        raise ValueError(f"{key} 仅允许普通十进制，整数和小数部分各最多 32 位")
    n = D(raw)
    if n < ZERO or (not allow_zero and n == ZERO):
        raise ValueError(f"{key} 超出允许范围")
    return n if n else ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    return number(raw, allow_zero=True)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def validate(data):
    if not isinstance(data, dict) or not REQUIRED <= data.keys() <= REQUIRED | OPTIONAL:
        raise ValueError("需要单个矩阵对象，请核对必填字段和可选字段")
    axis = data["split_axis"]
    if axis not in ("rows", "columns"):
        raise ValueError("split_axis 仅限 rows 或 columns")
    sizes = {}
    for key in SIZES:
        n = number(data[key], key)
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须是整数")
        sizes[key] = n.to_integral_value()
    count = sizes["device_count"]
    if count > D(65536):
        raise ValueError("最多输出 65536 个分片")
    ids = data["device_ids"] if "device_ids" in data else [f"gpu{i}" for i in range(int(count))]
    if not isinstance(ids, list) or len(ids) != count:
        raise ValueError("device_ids 数量须等于 device_count")
    if any(not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", s)
           for s in ids):
        raise ValueError("设备标识只接受 1 至 64 位 ASCII 字母、数字、下划线或连字符")
    if len(set(ids)) != len(ids):
        raise ValueError("设备标识重复")
    cost = number(data["bytes_per_element"], "bytes_per_element")
    limit = (number(data["max_extra_bytes"], "max_extra_bytes", allow_zero=True)
             if "max_extra_bytes" in data else None)
    return sizes, axis, ids, cost, limit


def calculate(data):
    with localcontext() as ctx:
        # Three 32-digit factors, device count and up to 32 decimal places.
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        sizes, axis, ids, cost, limit = validate(data)
        length = sizes[axis]
        cross = sizes["columns" if axis == "rows" else "rows"]
        count, tile = sizes["device_count"], sizes["tile_multiple"]
        block = count * tile
        width = ((length + block - ONE) // block) * tile
        padded = width * count
        dummy = (padded - length) * cross
        extra = dummy * cost
        pct = ((padded - length) * D(100) / length).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        shards = []
        start = ZERO
        for device in ids:
            end = min(start + width, length)
            missing = (width - (end - start)) * cross
            shards.append(dict(device_id=device, start=int(start), end=int(end),
                               dummy_elements=int(missing)))
            start = end

        alerts = []
        if limit is not None and extra > limit:
            alerts.append(dict(level="CRITICAL", code="EXTRA_BYTES_OVER_LIMIT",
                               message="额外权重字节数超过拟议预算。"))
        elif dummy:
            alerts.append(dict(level="WARNING", code="PADDING",
                               message="存在补齐元素，请核对额外权重开销。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    **{k: int(v) for k, v in sizes.items()}, split_axis=axis,
                    bytes_per_element=plain(cost),
                    max_extra_bytes=None if limit is None else plain(limit),
                    shard_width=int(width), padded_axis_size=int(padded),
                    total_dummy_elements=int(dummy), extra_weight_bytes=plain(extra),
                    overhead_pct=format(pct, "f"), shards=shards, alerts=alerts)


def build_demo_data():
    return dict(rows=4096, columns=4100, split_axis="columns", device_count=4,
                tile_multiple=128, bytes_per_element=2, max_extra_bytes=4000000)


def render_markdown(r):
    axis = "行" if r["split_axis"] == "rows" else "列"
    budget = r["max_extra_bytes"] if r["max_extra_bytes"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"额外字节预算（{POLICY}）为 {budget}。",
             "", "## 权重开销", "",
             f"矩阵 {r['rows']} × {r['columns']}，每元素 {r['bytes_per_element']} 字节。"
             f"按{axis}切分至 {r['device_count']} 台设备，对齐倍数 {r['tile_multiple']}。",
             f"每片 {r['shard_width']} {axis}，补齐后共 {r['padded_axis_size']} {axis}。"
             f"补齐 {r['total_dummy_elements']} 个元素，额外权重 {r['extra_weight_bytes']} 字节"
             f"（原权重的 {r['overhead_pct']}%）。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 分片明细", "", f"|设备|原始{axis}范围（从 0 起，右端不含）|补齐元素|",
                  "|---|---|---:|"])
    lines.extend(f"|`{s['device_id']}`|[{s['start']}, {s['end']})|{s['dummy_elements']}|"
                 for s in r["shards"])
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
    parser.add_argument("--strict-exit", action="store_true", help="超预算返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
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
