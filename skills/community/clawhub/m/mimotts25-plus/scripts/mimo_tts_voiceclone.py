#!/usr/bin/env python3
"""MiMo V2.5 TTS — 音频样本复刻音色 (mimo-v2.5-tts-voiceclone)"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

try:
    from _mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        MimoTtsError,
        call_tts_api,
        encode_voice_sample,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )
except ImportError:
    from scripts._mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        MimoTtsError,
        call_tts_api,
        encode_voice_sample,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="MiMo V2.5 TTS 音频样本复刻音色 (mimo-v2.5-tts-voiceclone)",
        epilog=(
            "安全与合规提示: 本脚本会将完整的 MP3/WAV 音色样本及文本通过 HTTPS 上传至小米 MiMo 官方云端 API "
            "(默认 api.xiaomimimo.com，可选 --region cn 切换至 token-plan-cn.xiaomimimo.com)。"
            "声纹属于敏感生物特征数据，仅限上传您本人或已获得明确书面授权的音频样本，请勿包含无关对话或敏感背景音。"
        ),
    )
    parser.add_argument("--text", required=True, help="要合成的文本")
    parser.add_argument(
        "--voice-file",
        required=True,
        help="音色样本音频文件路径（仅支持合法 mp3/wav，Base64 编码后 <= 10 MB）",
    )
    parser.add_argument(
        "--context",
        default="",
        help="自然语言风格控制指令 / 导演模式（支持中英文）",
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


def encode_voice_file(file_path: str) -> str:
    """Backward-compatible wrapper returning the validated data URI for a voice sample."""
    data_uri, _ = encode_voice_sample(file_path)
    return data_uri


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        output_path = resolve_output_path(args.output, args.format)
        api_key = get_api_key()
        voice_data_uri = encode_voice_file(args.voice_file)

        payload = {
            "model": "mimo-v2.5-tts-voiceclone",
            "messages": [
                {"role": "user", "content": args.context},
                {"role": "assistant", "content": args.text},
            ],
            "audio": {"format": args.format, "voice": voice_data_uri},
        }
        audio_bytes = call_tts_api(
            payload,
            api_key,
            region=args.region,
            max_retries=args.max_retries,
            is_voice_clone=True,
        )
        write_audio_atomic(output_path, audio_bytes)
    except MimoTtsError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
