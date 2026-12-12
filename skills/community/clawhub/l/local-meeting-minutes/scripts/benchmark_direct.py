"""沙箱适配 Benchmark - 直接调用 orchestrator，三后端实测对比。"""
from __future__ import annotations

import json
import os
import platform
import sys
import time
from typing import Dict, List

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))

from config import get_settings
from tracing import new_trace_id
from orchestrator import run as orchestrator_run


def _run_async(coro):
    try:
        while True:
            coro.send(None)
    except StopIteration as e:
        return e.value


def _detect_devices() -> List[str]:
    try:
        try:
            from openvino.runtime import Core
        except ImportError:
            from openvino import Core
        core = Core()
        available = [d.lower() for d in core.available_devices]
        return sorted(available, key=lambda d: {"npu": 0, "gpu": 1, "cpu": 2}.get(d, 99))
    except Exception:
        return ["cpu"]


def main(sample_audio: str = "demo/samples/single_zh.wav", repeat: int = 3):
    import datetime
    devices = _detect_devices()
    print(f"[INFO] Detected devices: {devices}")
    print(f"[INFO] Sample: {sample_audio}, repeat: {repeat}\n")

    settings = get_settings()
    results = []

    for device in devices:
        print(f"[BENCHMARK] {device.upper()} x{repeat} (warmup=1)")
        durations = []
        for i in range(repeat + 1):
            os.environ["BACKEND_PREFERENCE"] = device
            t0 = time.time()
            resp = _run_async(orchestrator_run(
                file_path=os.path.abspath(sample_audio),
                output_format="json",
                style="concise",
                settings=settings,
                trace_id=new_trace_id(),
            ))
            elapsed = time.time() - t0
            ok = resp.status == "success"
            tag = "warmup" if i == 0 else f"run {i}"
            print(f"  {tag}: {elapsed:.2f}s, success={ok}")
            if i > 0:
                durations.append(elapsed)
            ok = resp.status == "success"
            print(f"  Run {i+1}: {elapsed:.2f}s, success={ok}, warnings={len(resp.warnings)}")
        avg = sum(durations) / len(durations)
        results.append({"device": device, "durations": durations, "avg": avg, "repeat": repeat})
        print(f"  => Avg: {avg:.2f}s\n")

    lines = [
        "# 异构加速 Benchmark 报告",
        "",
        f"**生成时间**: {datetime.datetime.now().isoformat()}",
        f"**样例音频**: `{sample_audio}`",
        f"**操作系统**: {platform.system()} {platform.release()}",
        f"**Python 版本**: {platform.python_version()}",
        "",
        "## 环境信息",
        "",
        f"- OS: {platform.system()} {platform.release()}",
        f"- Python: {platform.python_version()}",
    ]
    try:
        import openvino
        lines.append(f"- OpenVINO: {openvino.__version__}")
    except Exception:
        lines.append("- OpenVINO: 未安装")
    lines.append(f"- 探测设备: {devices}")

    lines.extend(["", "## 原始数据", ""])
    for r in results:
        lines.append(f"### {r['device'].upper()} (重复 {r['repeat']} 次)")
        lines.append("")
        lines.append(f"- 耗时(秒): {[round(d, 2) for d in r['durations']]}")
        lines.append(f"- 平均耗时: {r['avg']:.2f}s")
        lines.append("")

    lines.extend(["", "## 汇总对比", "", "| 后端 | 平均耗时(秒) | 最小耗时(秒) | 最大耗时(秒) |", "|------|-------------|-------------|-------------|"])
    for r in results:
        lines.append(f"| {r['device'].upper()} | {r['avg']:.2f} | {min(r['durations']):.2f} | {max(r['durations']):.2f} |")

    lines.extend(["", "## 结论摘要", ""])
    if len(results) >= 2:
        fastest = min(results, key=lambda r: r["avg"])
        slowest = max(results, key=lambda r: r["avg"])
        if fastest["device"] != slowest["device"]:
            speedup = slowest["avg"] / fastest["avg"]
            lines.append(f"{fastest['device'].upper()} 比 {slowest['device'].upper()} 快 {speedup:.2f} 倍。")

    lines.extend(["", "## 复现步骤", "", "```bash", f"python scripts/benchmark_backends.py --sample-audio {sample_audio}", "```"])

    with open("reports/benchmark_backends.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Report saved to reports/benchmark_backends.md")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-audio", default="demo/samples/single_zh.wav")
    parser.add_argument("--repeat", type=int, default=3)
    args = parser.parse_args()
    main(args.sample_audio, args.repeat)