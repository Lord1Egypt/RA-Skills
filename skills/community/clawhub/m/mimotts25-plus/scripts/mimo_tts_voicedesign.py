#!/usr/bin/env python3
"""MiMo V2.5 TTS — 文本描述定制音色 (mimo-v2.5-tts-voicedesign)"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

try:
    from _mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        MimoTtsError,
        call_tts_api_detailed,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )
except ImportError:
    from scripts._mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        MimoTtsError,
        call_tts_api_detailed,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="MiMo V2.5 TTS 文本描述定制音色 (mimo-v2.5-tts-voicedesign)",
        epilog=(
            "安全提示: 本脚本会将文本与音色描述通过 HTTPS 发送至小米 MiMo 官方云端 API "
            "(默认 api.xiaomimimo.com，可选 --region cn 切换至 token-plan-cn.xiaomimimo.com)。请勿提交高度机密或未授权内容。"
        ),
    )
    parser.add_argument(
        "--text",
        default=None,
        help="要合成的文本（开启 --optimize-text-preview 时可省略，由模型自动生成贴合音色的试听文案）",
    )
    parser.add_argument(
        "--context",
        required=True,
        help="音色描述 / 自然语言风格控制指令（支持中英文，建议 1-4 句）",
    )
    parser.add_argument(
        "--optimize-text-preview",
        action="store_true",
        help="开启官方试听文案优化 (audio.optimize_text_preview=true)，自动润色或生成贴合音色的文本",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="输出音频路径（默认读取 MIMO_OUTPUT，否则按格式自动命名如 output.mp3 / output.wav）",
    )
    parser.add_argument(
        "--format",
        default="mp3",
        choices=list(ALLOWED_OUTPUT_FORMATS),
        help="音频格式 (默认: mp3；官方支持 mp3/wav/pcm/pcm16)",
    )
    parser.add_argument(
        "--region",
        default=None,
        choices=sorted(OFFICIAL_ENDPOINTS.keys()),
        help="小米 MiMo 官方集群区域 (global: api.xiaomimimo.com [默认] / cn: token-plan-cn.xiaomimimo.com)",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="遇到限流或临时网络错误时的最大重试次数 (默认: 3)",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        if not args.text and not args.optimize_text_preview:
            raise MimoTtsError("请提供 --text，或开启 --optimize-text-preview 由模型自动生成试听文本。")

        output_path = resolve_output_path(args.output, args.format)
        api_key = get_api_key()

        messages = [{"role": "user", "content": args.context}]
        if args.text:
            messages.append({"role": "assistant", "content": args.text})

        audio_cfg = {"format": args.format}
        if args.optimize_text_preview:
            audio_cfg["optimize_text_preview"] = True

        payload = {
            "model": "mimo-v2.5-tts-voicedesign",
            "messages": messages,
            "audio": audio_cfg,
        }
        result = call_tts_api_detailed(
            payload,
            api_key,
            region=args.region,
            max_retries=args.max_retries,
        )
        write_audio_atomic(output_path, result.audio_bytes)
        if result.final_text_preview:
            print(f"[MiMo TTS] 优化后试听文本: {result.final_text_preview}", file=sys.stderr)
    except MimoTtsError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
