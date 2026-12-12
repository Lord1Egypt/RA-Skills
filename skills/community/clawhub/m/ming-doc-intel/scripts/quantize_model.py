#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ming-doc-intel · OpenVINO 量化脚本（"模型脚本"交付物）

把 HuggingFace 上的 Qwen 系列基座（默认 Qwen3-4B）转换为 OpenVINO int4 权重量化 IR，
使其可在 Intel CPU / 集成 GPU(iGPU) / NPU 上被 openvino_genai.LLMPipeline 直接加载。

这正是英特尔 × 魔搭「Production AI Skills 大赛」20%「工具使用」分项的核心：
  OpenVINO 量化 + Intel 加速 + 实测延迟（见 benchmark_openvino.py）。

用法：
  # 默认：下载 Qwen3-4B 并量化到 ~/.cache/openvino_models/qwen3-4b-int4
  python scripts/quantize_model.py

  # 指定模型与输出目录
  python scripts/quantize_model.py --model Qwen/Qwen3-4B --output ./models/qwen3-4b-int4

  # 使用镜像（国内 HF 被墙时）
  HF_ENDPOINT=https://hf-mirror.com python scripts/quantize_model.py

依赖：optimum-intel, nncf, transformers, huggingface_hub, openvino, openvino-genai
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description="OpenVINO int4 量化（Qwen 系列）")
    ap.add_argument("--model", default="Qwen/Qwen3-4B",
                    help="HuggingFace 基座模型 id，如 Qwen/Qwen3-4B、Qwen/Qwen2.5-7B")
    ap.add_argument("--output", default=None,
                    help="输出目录（默认 ~/.cache/openvino_models/qwen3-4b-int4）")
    ap.add_argument("--weight-format", default="int4",
                    choices=["int4", "int8", "fp16"], help="权重量化格式")
    ap.add_argument("--device", default="GPU",
                    help="目标设备提示（仅用于日志）：CPU / GPU / NPU")
    args = ap.parse_args()

    output = args.output or os.path.expanduser("~/.cache/openvino_models/qwen3-4b-int4")
    os.makedirs(output, exist_ok=True)

    # 国内环境自动走镜像（可被环境变量覆盖）
    hf_endpoint = os.environ.get("HF_ENDPOINT") or "https://hf-mirror.com"
    os.environ["HF_ENDPOINT"] = hf_endpoint
    print(f"[quantize] HF_ENDPOINT={hf_endpoint}")
    print(f"[quantize] 源模型: {args.model}")
    print(f"[quantize] 目标格式: {args.weight_format}")
    print(f"[quantize] 输出目录: {output}")

    # 优先用 optimum-cli（最干净、可复现）：
    #   optimum-cli export openvino --model <id> --weight-format int4 --output <dir>
    try:
        cmd = [
            sys.executable, "-m", "optimum.exporters.openvino",
            "export", "openvino",
            "--model", args.model,
            "--weight-format", args.weight_format,
            "--output", output,
        ]
        print("[quantize] 运行:", " ".join(cmd))
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"[quantize] optimum-cli 失败（{e}），尝试 Python API 回退…")
        _export_via_api(args.model, output, args.weight_format)

    # 校验产物
    xml_path = os.path.join(output, "openvino_model.xml")
    if os.path.exists(xml_path):
        size_mb = os.path.getsize(xml_path) / 1e6
        print(f"[quantize] ✅ 成功：{xml_path} ({size_mb:.1f} MB)")
        print(f"[quantize] 下一步：python scripts/benchmark_openvino.py --model-dir {output}")
    else:
        print("[quantize] ❌ 未找到 openvino_model.xml，量化可能失败。")
        sys.exit(1)


def _export_via_api(model_id: str, output: str, weight_format: str):
    """回退：用 optimum.intel 的 OVModelForCausalLM 直接导出 + int4 量化。"""
    from optimum.intel import OVModelForCausalLM
    from transformers import AutoTokenizer

    if weight_format == "int4":
        model = OVModelForCausalLM.from_pretrained(
            model_id, export=True, load_in_4bit=True)
    else:
        model = OVModelForCausalLM.from_pretrained(
            model_id, export=True)
    model.save_pretrained(output)

    tok = AutoTokenizer.from_pretrained(model_id)
    tok.save_pretrained(output)


if __name__ == "__main__":
    main()
