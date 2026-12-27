#!/usr/bin/env python3
"""大模型与视频推理显存预算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业大模型与多路视频 AI 推理 GPU 显存占用（KV Cache/量化）、并发配比与算力选型核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助估算，非最终审计结论。总量下限假设理想分配，须另行验证逐卡放置、互联与吞吐。"
WIDTH = {"FP16": D(2), "BF16": D(2), "INT8": D(1), "INT4": D("0.5")}
GB = D("1000000000")
REQUIRED = """id params_b precision layers kv_heads head_dim ctx_len kv_bytes concurrency
activation_gb runtime_gb gpu_count single_gpu_vram_gb gpus_per_server tensor_parallel""".split()
OPTIONAL = {"safe_utilization_cap", "streams", "vram_per_stream_gb"}


def fixed(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def number(value, key, *, integer=False, zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    if (not n.is_finite() or not 0 <= n < GB or n.as_tuple().exponent < -9
            or (not zero and not n) or (integer and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值、精度或整数约束不符")
    return n or D(0)


def ceil_ratio(a, b):
    q, r = divmod(a, b)
    return int(q + D(int(bool(r))))


def size(row):
    if not isinstance(row, dict) or not set(REQUIRED) <= row.keys() <= set(REQUIRED) | OPTIONAL:
        raise ValueError("方案字段缺失或多余")
    label = row["id"]
    if not isinstance(label, str) or not re.fullmatch("[A-Z]{1,16}", label):
        raise ValueError("id 须为 1 至 16 位大写英文字母")
    precision = row["precision"]
    if not isinstance(precision, str) or precision not in WIDTH:
        raise ValueError("precision 不支持")

    def count(key):
        return number(row[key], key, integer=True)

    params = number(row["params_b"], "params_b")
    layers, heads, dim = count("layers"), count("kv_heads"), count("head_dim")
    length, concurrency = count("ctx_len"), count("concurrency")
    kv = number(row["kv_bytes"], "kv_bytes")
    if kv not in (D("0.5"), D(1), D(2), D(4)):
        raise ValueError("kv_bytes 须为 0.5、1、2 或 4")
    activation = number(row["activation_gb"], "activation_gb", zero=True)
    runtime = number(row["runtime_gb"], "runtime_gb", zero=True)
    streams = number(row.get("streams", 0), "streams", integer=True, zero=True)
    per_stream = number(row.get("vram_per_stream_gb", 0), "vram_per_stream_gb", zero=True)
    if bool(streams) != bool(per_stream):
        raise ValueError("视频路数和单路显存须同时为正或同时为零")
    cards, slots, tp = count("gpu_count"), count("gpus_per_server"), count("tensor_parallel")
    cap = number(row.get("safe_utilization_cap", "0.85"), "safe_utilization_cap")
    if cap > 1:
        raise ValueError("safe_utilization_cap 不得超过 1")
    usable = number(row["single_gpu_vram_gb"], "single_gpu_vram_gb") * cap
    weights = params * WIDTH[precision]
    seq = D(2) * layers * heads * dim * length * kv / GB
    cache = seq * concurrency
    video = streams * per_stream
    model = weights + cache + activation + runtime
    peak = model + video
    budget = usable * cards
    minimum = ceil_ratio(peak, usable)
    alerts = []

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    if tp > cards:
        critical("TP_COUNT", "并行组所需卡数超过已配卡数。")
    if heads % tp:
        critical("TP_HEADS", "KV 头数无法按并行度均分。")
    if model > tp * usable:
        critical("TP_OOM", "单个并行组的安全显存不足以承载模型及并发。")
    feasible = not alerts
    if peak > budget:
        critical("OOM", "混合峰值超过总安全显存，存在显存不足风险。")
    elif peak == budget:
        alerts.append(dict(level="WARNING", code="NO_HEADROOM", message="已用尽安全预算。"))
    return dict(id=label, precision=precision, concurrency=int(concurrency), streams=int(streams),
                safe_utilization_cap=fixed(cap), weights_gb=fixed(weights),
                kv_per_sequence_gb=fixed(seq), kv_total_gb=fixed(cache),
                activation_gb=fixed(activation), runtime_gb=fixed(runtime), video_gb=fixed(video),
                peak_gb=fixed(peak), safe_capacity_gb=fixed(budget), headroom_gb=fixed(budget-peak),
                gpu_count=int(cards), gpus_per_server=int(slots), min_gpu_count=minimum,
                min_server_count=ceil_ratio(D(minimum), slots), tensor_parallel=int(tp),
                tp_feasible=feasible, alerts=alerts)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("根对象须仅包含 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("scenarios 须包含 1 至 1000 个方案")
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        results = [size(row) for row in rows]
    if len({r["id"] for r in results}) != len(results):
        raise ValueError("方案 id 重复")
    return dict(policy=POLICY, disclaimer=NOTICE, scenarios=results)


def build_demo_data():
    base = dict(params_b=32, precision="INT8", layers=64, kv_heads=8, head_dim=128,
                ctx_len=8192, kv_bytes=2, concurrency=8, activation_gb=4, runtime_gb=2,
                streams=12, vram_per_stream_gb="0.5", gpu_count=2, single_gpu_vram_gb=48,
                gpus_per_server=4, tensor_parallel=2)
    return {"scenarios": [dict(base, id="BASE"), dict(base, id="PEAK", concurrency=24)]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["policy"], "", report["disclaimer"]]
    for r in report["scenarios"]:
        tp = "可行" if r["tp_feasible"] else "不可行"
        lines += ["", f"## 方案 {r['id']}（{r['precision']}）", "",
                  f"并发 {r['concurrency']}，视频 {r['streams']} 路，已配 {r['gpu_count']} 卡，"
                  f"安全利用率上限 {r['safe_utilization_cap']}。", "",
                  "|权重 GB|单序列 KV GB|总 KV GB|激活 GB|运行时 GB|视频 GB|",
                  "|---:|---:|---:|---:|---:|---:|",
                  f"|{r['weights_gb']}|{r['kv_per_sequence_gb']}|{r['kv_total_gb']}|"
                  f"{r['activation_gb']}|{r['runtime_gb']}|{r['video_gb']}|", "",
                  f"峰值 **{r['peak_gb']} GB**，安全预算 {r['safe_capacity_gb']} GB，"
                  f"余量 **{r['headroom_gb']} GB**。", "",
                  f"总量下限 {r['min_gpu_count']} 卡，按每台 {r['gpus_per_server']} 卡计"
                  f"至少 {r['min_server_count']} 台。模型张量并行度 {r['tensor_parallel']}，{tp}。", ""]
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
        if not r["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件读取、编码、嵌套深度或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["scenarios"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
