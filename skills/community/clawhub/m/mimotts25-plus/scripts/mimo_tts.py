#!/usr/bin/env python3
"""MiMo V2.5 TTS — 预置音色语音合成 (mimo-v2.5-tts)"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

try:
    from _mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        PRESET_VOICES_V25,
        MimoTtsError,
        call_tts_api,
        call_tts_api_stream,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )
except ImportError:
    from scripts._mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        PRESET_VOICES_V25,
        MimoTtsError,
        call_tts_api,
        call_tts_api_stream,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )

PRESET_VOICES = list(PRESET_VOICES_V25)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="MiMo V2.5 TTS 预置音色语音合成 (mimo-v2.5-tts)",
        epilog=(
            "安全提示: 本脚本会将文本与风格指令通过 HTTPS 发送至小米 MiMo 官方云端 API "
            "(默认 api.xiaomimimo.com，可选 --region cn 切换至 token-plan-cn.xiaomimimo.com)。请勿提交高度机密或未授权内容。"
        ),
    )
    parser.add_argument("--text", required=True, help="要合成的文本")
    parser.add_argument(
        "--voice",
        default="mimo_default",
        choices=PRESET_VOICES,
        help="预置音色 (默认: mimo_default，中国集群对应冰糖，其他集群对应 Mia)",
    )
    parser.add_argument("--context", default="", help="自然语言风格控制指令 / 导演模式（支持中英文）")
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
        "--stream",
        action="store_true",
        help="启用实时 SSE 流式合成（mimo-v2.5-tts 低延迟流式，接收 24kHz PCM16 并自动封装为 .wav 或保存 .pcm）",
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
        output_path = resolve_output_path(args.output, args.format, stream=args.stream)
        api_key = get_api_key()

        messages = []
        if args.context:
            messages.append({"role": "user", "content": args.context})
        messages.append({"role": "assistant", "content": args.text})

        payload = {
            "model": "mimo-v2.5-tts",
            "messages": messages,
            "audio": {"format": args.format, "voice": args.voice},
        }
        if args.stream:
            result = call_tts_api_stream(
                payload,
                api_key,
                region=args.region,
                max_retries=args.max_retries,
                wrap_wav=(output_path.suffix.lower() == ".wav"),
            )
            audio_bytes = result.audio_bytes
        else:
            audio_bytes = call_tts_api(
                payload,
                api_key,
                region=args.region,
                max_retries=args.max_retries,
            )
        write_audio_atomic(output_path, audio_bytes)
    except MimoTtsError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
