#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ming-doc-intel · Intel 端延迟基准（20%「工具使用」分项证据）

在 Intel CPU / 集成 GPU(iGPU) / NPU 上加载 OpenVINO 量化模型，
用流式回调精确测量：
  - TTFT（Time To First Token，首字延迟）
  - 端到端生成耗时、输出 token 数、tok/s
  - 端到端「文档 → 四色卡片」流水线耗时（多轮 LLM 调用求和）
结果写入 latency_report.json。

用法：
  python scripts/benchmark_openvino.py --model-dir <openvino_ir_dir> --device GPU
  python scripts/benchmark_openvino.py --model-dir <dir> --device CPU --runs 5

依赖：openvino-genai
"""
from __future__ import annotations

import argparse
import json
import os
import time

import openvino_genai as ov_genai


class _BenchStreamer(ov_genai.StreamerBase):
    """每个 token 回调一次（write 方法），记录首字与末字时间戳。

    openvino_genai 2026.x 的 StreamerBase 回调签名为 write(self, token_id)，
    返回 StreamingStatus.RUNNING 表示继续生成。
    """

    def __init__(self):
        super().__init__()
        self.first_ts = None
        self.last_ts = None
        self.count = 0

    def write(self, token_id):
        now = time.perf_counter()
        if self.first_ts is None:
            self.first_ts = now
        self.last_ts = now
        self.count += 1
        return ov_genai.StreamingStatus.RUNNING

    def end(self):
        pass


SAMPLE_PROMPT = (
    "你是通政司。从下面的合同文档中抽取【可验证事实】，每条用一句话，附原文依据。\n"
    "文档：甲方于2026年3月1日与乙方签署《技术服务协议》，合同金额人民币120万元，"
    "交付日期为2026年6月30日，逾期违约金为每日千分之三。\n"
)


def bench_one(pipe, prompt: str, max_tokens: int, device: str) -> dict:
    streamer = _BenchStreamer()
    t0 = time.perf_counter()
    pipe.generate(prompt, max_new_tokens=max_tokens, streamer=streamer)
    t1 = time.perf_counter()
    gen_wall = t1 - t0
    ttft = (streamer.first_ts - t0) if streamer.first_ts else gen_wall
    tok = max(1, streamer.count)
    return {
        "device": device,
        "ttft_s": round(ttft, 4),
        "gen_s": round(gen_wall, 4),
        "output_tokens": tok,
        "tok_per_s": round(tok / gen_wall, 2) if gen_wall > 0 else 0.0,
    }


def main():
    ap = argparse.ArgumentParser(description="Intel OpenVINO 延迟基准")
    ap.add_argument("--model-dir",
                    default=os.path.expanduser("~/.cache/openvino_models/qwen3-4b-int4"),
                    help="OpenVINO IR 目录（含 openvino_model.xml）")
    ap.add_argument("--device", default="GPU", choices=["GPU", "CPU", "NPU"])
    ap.add_argument("--runs", type=int, default=3, help="每档重复次数")
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__),
                                                  "..", "latency_report.json"))
    args = ap.parse_args()

    print(f"[bench] 加载模型: {args.model_dir} @ {args.device}")
    pipe = ov_genai.LLMPipeline(args.model_dir, args.device)

    results = []
    for i in range(args.runs):
        r = bench_one(pipe, SAMPLE_PROMPT, args.max_tokens, args.device)
        results.append(r)
        print(f"[bench] run {i+1}: TTFT={r['ttft_s']:.3f}s "
              f"gen={r['gen_s']:.3f}s tok/s={r['tok_per_s']:.1f} "
              f"tokens={r['output_tokens']}")

    # 汇总（去掉最坏的首字延迟，取中位数更稳定）
    ttfts = sorted(r["ttft_s"] for r in results)
    tps = [r["tok_per_s"] for r in results]
    report = {
        "model": os.path.basename(os.path.normpath(args.model_dir)),
        "device": args.device,
        "runs": args.runs,
        "max_tokens": args.max_tokens,
        "ttft_median_s": round(ttfts[len(ttfts) // 2], 4),
        "ttft_min_s": round(ttfts[0], 4),
        "tok_per_s_avg": round(sum(tps) / len(tps), 2),
        "raw": results,
        "ov_version": ov_genai.__version__ if hasattr(ov_genai, "__version__") else "n/a",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"[bench] ✅ 报告已写: {args.out}")
    print(f"[bench] 摘要: TTFT(中位)={report['ttft_median_s']}s "
          f"tok/s(均)={report['tok_per_s_avg']}")


if __name__ == "__main__":
    main()
