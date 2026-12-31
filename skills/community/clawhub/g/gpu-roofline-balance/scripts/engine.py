#!/usr/bin/env python3
"""算子屋顶线带宽瓶颈测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "算子屋顶线带宽瓶颈测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，理论下界不代表实测性能，不作为最终审计或验收结论。"
SCALE = D("0.000000000001")
LABELS = {"MEMORY": "带宽", "COMPUTE": "计算", "BALANCED": "均衡", None: "不可判定"}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型无效")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,47})(?:\.[0-9]{1,24})?", token):
        raise ValueError("须为普通十进制数，整数最多 48 位，小数最多 24 位")
    n = D(token)
    return n if n else D(0)


def count(value, key):
    n = number(value)
    if n < 0 or n != n.to_integral_value():
        raise ValueError(f"{key} 必须为非负整数")
    return n.to_integral_value()


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    return format((a / b).quantize(SCALE, rounding=ROUND_HALF_UP), "f")


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象字段必须恰为 {names}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def calculate(data):
    with localcontext() as ctx:
        # 交叉乘积及串行总分子精确保留，除法预留足够位数区分半舍入边界。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "peak_ops_per_second bandwidth_bytes_per_second kernels")
    peak = number(data["peak_ops_per_second"])
    bandwidth = number(data["bandwidth_bytes_per_second"])
    kernels = data["kernels"]
    if not isinstance(kernels, list) or not 1 <= len(kernels) <= 10000:
        raise ValueError("kernels 须含 1 至 10000 个算子")
    rows, alerts = [], []

    def critical(code, message, kernel_id=None):
        alerts.append(dict(level="CRITICAL", code=code, message=message, id=kernel_id))

    if peak <= 0:
        critical("NONPOSITIVE_PEAK", "峰值算力必须大于零")
    if bandwidth <= 0:
        critical("NONPOSITIVE_BANDWIDTH", "带宽必须大于零")
    valid_rates = peak > 0 and bandwidth > 0
    seen = set()
    numerator = D(0)
    for kernel in kernels:
        fields(kernel, "id operations bytes")
        key = kernel["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff.-]{1,64}", key):
            raise ValueError("算子 ID 格式无效")
        if key in seen:
            raise ValueError("算子 ID 重复")
        seen.add(key)
        ops = count(kernel["operations"], "operations")
        size = count(kernel["bytes"], "bytes")
        row = dict(id=key, operations=plain(ops), bytes=plain(size),
                   intensity=ratio(ops, size) if size else None,
                   compute_s=None, transfer_s=None, bound_s=None, binding=None)
        rows.append(row)
        if not size:
            critical("ZERO_BYTES", "传输字节为零，无法确定算术强度", key)
        if not size or not valid_rates:
            continue
        # 公分母为 peak * bandwidth，直接比较和累加分子。
        compute = ops * bandwidth
        transfer = size * peak
        binding = "BALANCED"
        if compute > transfer:
            binding = "COMPUTE"
        elif compute < transfer:
            binding = "MEMORY"
        numerator += max(compute, transfer)
        row.update(compute_s=ratio(ops, peak), transfer_s=ratio(size, bandwidth),
                   binding=binding)
        row["bound_s"] = row["compute_s"] if compute >= transfer else row["transfer_s"]

    return dict(skill_id="450_gpu_roofline_balance", policy=POLICY, disclaimer=NOTICE,
                peak_ops_per_second=plain(peak), bandwidth_bytes_per_second=plain(bandwidth),
                ridge=ratio(peak, bandwidth) if valid_rates else None,
                kernels=rows, serial_s=None if alerts else ratio(numerator, peak * bandwidth),
                alerts=alerts)


def build_demo_data():
    return dict(peak_ops_per_second=8000000000000, bandwidth_bytes_per_second=500000000000,
                kernels=[dict(id="读取", operations=8000000, bytes=4000000),
                         dict(id="乘加", operations=128000000, bytes=4000000),
                         dict(id="待核实", operations=64000, bytes=0)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"未确认参数为{r['policy']}。",
             f"峰值算力 {r['peak_ops_per_second']} op/s，带宽 {r['bandwidth_bytes_per_second']} B/s，"
             f"拐点 {r['ridge'] or '不可用'} op/B。", "", "## 串行算子", "",
             "|ID|运算次数|传输字节|强度 (op/B)|计算 (s)|传输 (s)|下界 (s)|制约资源|",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in r["kernels"]:
        values = [row[k] or "—" for k in ("operations", "bytes", "intensity", "compute_s",
                                          "transfer_s", "bound_s")]
        lines.append(f"|`{row['id']}`|" + "|".join(values)
                     + f"|{LABELS[row['binding']]}|")
    total = r["serial_s"] + " s" if r["serial_s"] else "不可用，请核实异常输入"
    lines.extend(["", f"**串行总耗时下界**　{total}", "", "## 风险提示", ""])
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{a['id'] or '全局'}　{a['message']}")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重异常返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
