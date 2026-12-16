#!/usr/bin/env python3
"""MiMo TTS 2.5 Plus — 统一入口 (兼容官方 + 增强快捷模式)"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Dict, List, Optional, Sequence, Tuple

try:
    from _mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        PRESET_VOICES_V2,
        PRESET_VOICES_V25,
        MimoTtsError,
        TtsResult,
        call_tts_api_detailed,
        call_tts_api_stream,
        encode_voice_sample,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )
except ImportError:
    from scripts._mimo_client import (
        ALLOWED_OUTPUT_FORMATS,
        OFFICIAL_ENDPOINTS,
        PRESET_VOICES_V2,
        PRESET_VOICES_V25,
        MimoTtsError,
        TtsResult,
        call_tts_api_detailed,
        call_tts_api_stream,
        encode_voice_sample,
        get_api_key,
        resolve_output_path,
        write_audio_atomic,
    )

V25_VOICES = list(PRESET_VOICES_V25)
V2_VOICES = list(PRESET_VOICES_V2)

AVAILABLE_MODELS: Dict[str, List[str]] = {
    "mimo-v2.5-tts": V25_VOICES,
    "mimo-v2-tts": V2_VOICES,
    "mimo-v2.5-tts-voiceclone": ["使用音频样本作为音色，无需指定预置音色"],
    "mimo-v2.5-tts-voicedesign": ["使用声音设计不需要指定音色"],
}

DEFAULT_MODEL = "mimo-v2.5-tts"
DEFAULT_VOICE = "冰糖"

# Backward-compatible error alias
TtsError = MimoTtsError


def _extract_style(text: str, style: Optional[str]) -> Tuple[str, Optional[str]]:
    text_clean = text
    extracted_style = style
    style_match = re.match(r"^<style>(.+?)</style>\s*", text)
    if style_match:
        extracted_style = style_match.group(1)
        text_clean = text[style_match.end():]
    return text_clean, extracted_style


def _build_payload(
    *,
    text: Optional[str],
    voice: str,
    model: str,
    style: Optional[str] = None,
    user_msg: Optional[str] = None,
    fmt: str = "mp3",
    is_voicedesign: bool = False,
    optimize_text_preview: bool = False,
) -> dict:
    audio_params: Dict[str, object] = {"format": fmt}
    if not is_voicedesign:
        audio_params["voice"] = voice
    if optimize_text_preview:
        audio_params["optimize_text_preview"] = True

    messages = []
    if user_msg is not None:
        messages.append({"role": "user", "content": user_msg})

    if text is not None:
        text_clean, extracted_style = _extract_style(text, style)
        assistant_content = f"（{extracted_style}）{text_clean}" if extracted_style else text_clean
        messages.append({"role": "assistant", "content": assistant_content})

    return {"model": model, "messages": messages, "audio": audio_params}


def synthesize_detailed(
    text: Optional[str],
    voice: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    style: Optional[str] = None,
    user_msg: Optional[str] = None,
    fmt: str = "mp3",
    max_retries: int = 3,
    is_voicedesign: bool = False,
    region: Optional[str] = None,
    is_voice_clone: bool = False,
    optimize_text_preview: bool = False,
    stream: bool = False,
    wrap_wav: bool = True,
) -> TtsResult:
    payload = _build_payload(
        text=text,
        voice=voice,
        model=model,
        style=style,
        user_msg=user_msg,
        fmt=fmt,
        is_voicedesign=is_voicedesign,
        optimize_text_preview=optimize_text_preview,
    )
    if stream:
        return call_tts_api_stream(
            payload,
            api_key,
            region=region,
            max_retries=max_retries,
            is_voice_clone=is_voice_clone,
            wrap_wav=wrap_wav,
        )
    return call_tts_api_detailed(
        payload,
        api_key,
        region=region,
        max_retries=max_retries,
        is_voice_clone=is_voice_clone,
    )


def synthesize(
    text: str,
    voice: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    style: Optional[str] = None,
    user_msg: Optional[str] = None,
    fmt: str = "mp3",
    max_retries: int = 3,
    is_voicedesign: bool = False,
    region: Optional[str] = None,
    is_voice_clone: bool = False,
) -> bytes:
    """Backward-compatible wrapper returning synthesized audio bytes."""
    return synthesize_detailed(
        text=text,
        voice=voice,
        api_key=api_key,
        model=model,
        style=style,
        user_msg=user_msg,
        fmt=fmt,
        max_retries=max_retries,
        is_voicedesign=is_voicedesign,
        region=region,
        is_voice_clone=is_voice_clone,
    ).audio_bytes


def _print_voices() -> None:
    print("可用音色:")
    for model_name, voices in AVAILABLE_MODELS.items():
        print(f"\n[{model_name}]")
        for voice in voices:
            print(f"  - {voice}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="MiMo TTS 2.5 Plus 统一语音合成入口",
        epilog=(
            "安全与合规提示: 本脚本仅连接小米 MiMo 官方 HTTPS 端点 "
            "(global: api.xiaomimimo.com [默认] / cn: token-plan-cn.xiaomimimo.com)。"
            "文本、风格指令及 --clone 指定的音频样本会发送至该官方云端接口；声音克隆仅限使用本人或已获明确授权的音频样本。"
        ),
    )
    parser.add_argument(
        "text",
        nargs="?",
        help="要合成的文本（在 --design 且开启 --optimize-text-preview 时可省略）",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="输出音频路径（默认读取 MIMO_OUTPUT，否则按格式自动命名如 output.mp3 / output.wav）",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=DEFAULT_MODEL,
        choices=list(AVAILABLE_MODELS.keys()),
        help=f"模型 (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "-v",
        "--voice",
        default=None,
        help=f"音色预设 (mimo-v2.5-tts 默认: {DEFAULT_VOICE}; mimo-v2-tts 默认: mimo_default)",
    )
    parser.add_argument(
        "-s",
        "--style",
        default=None,
        help="风格标签, e.g. '开心', '东北话', '悄悄话'",
    )
    parser.add_argument(
        "-f",
        "--format",
        default="mp3",
        choices=list(ALLOWED_OUTPUT_FORMATS),
        help="音频格式 (default: mp3；官方支持 mp3/wav/pcm/pcm16)",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--design",
        default=None,
        metavar="音色描述",
        help="声音设计模式：用文字描述音色（中英文均可，建议 1-4 句）",
    )
    mode_group.add_argument(
        "--clone",
        default=None,
        metavar="音频文件路径",
        help="声音克隆模式：用本地合法 mp3/wav 样本复刻音色（需本人或已获授权）",
    )
    parser.add_argument(
        "--user-msg",
        "--context",
        dest="user_msg",
        default=None,
        help="自然语言风格指令 / 导演模式（--context 为同义别名，支持中英文）",
    )
    parser.add_argument(
        "--optimize-text-preview",
        action="store_true",
        help="仅声音设计模式可用：开启 audio.optimize_text_preview 自动润色或生成试听文本",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="启用 SSE 流式合成（mimo-v2.5-tts 支持低延迟实时流式；接收 24kHz PCM16 并自动封装 .wav 或保存 .pcm）",
    )
    parser.add_argument(
        "--region",
        default=None,
        choices=sorted(OFFICIAL_ENDPOINTS.keys()),
        help="小米 MiMo 官方集群区域 (global: api.xiaomimimo.com [默认] / cn: token-plan-cn.xiaomimimo.com)",
    )
    parser.add_argument("--list-voices", action="store_true", help="列出所有可用音色")
    parser.add_argument("--list-models", action="store_true", help="列出所有可用模型")
    parser.add_argument("--list-formats", action="store_true", help="列出所有可用音频格式")
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="遇到限流或临时网络错误时的最大重试次数 (default: 3)",
    )
    return parser


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    return _build_parser().parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.list_voices:
        _print_voices()
        return 0
    if args.list_models:
        print("可用模型:")
        for m in AVAILABLE_MODELS:
            print(f"  - {m}")
        return 0
    if args.list_formats:
        print("可用音频格式:")
        for f in ALLOWED_OUTPUT_FORMATS:
            print(f"  - {f}")
        return 0

    is_design_mode = bool(args.design) or args.model == "mimo-v2.5-tts-voicedesign"
    if not args.text and not (is_design_mode and args.optimize_text_preview):
        parser.print_help()
        return 1

    try:
        if args.optimize_text_preview and not is_design_mode:
            raise MimoTtsError("--optimize-text-preview 仅支持声音设计模式 (--design / mimo-v2.5-tts-voicedesign)。")

        output_path = resolve_output_path(args.output, args.format, stream=args.stream)
        is_voice_clone = False

        if args.design:
            model = "mimo-v2.5-tts-voicedesign"
            user_msg = f"{args.design}\n{args.user_msg}" if args.user_msg else args.design
            voice = args.voice or DEFAULT_VOICE
            is_voicedesign = True
        elif args.clone:
            model = "mimo-v2.5-tts-voiceclone"
            voice, _ = encode_voice_sample(args.clone)
            user_msg = args.user_msg or ""
            is_voicedesign = False
            is_voice_clone = True
        else:
            model = args.model
            if model == "mimo-v2.5-tts-voicedesign":
                if not args.user_msg:
                    raise MimoTtsError("使用 mimo-v2.5-tts-voicedesign 模型时必须提供 --design 或 --context。")
                user_msg = args.user_msg
                voice = args.voice or DEFAULT_VOICE
                is_voicedesign = True
            elif model == "mimo-v2.5-tts-voiceclone":
                raise MimoTtsError("使用 mimo-v2.5-tts-voiceclone 模型时必须通过 --clone 指定音频文件。")
            else:
                voice = args.voice or (DEFAULT_VOICE if model == DEFAULT_MODEL else "mimo_default")
                valid_voices = AVAILABLE_MODELS.get(model, [])
                if voice not in valid_voices:
                    raise MimoTtsError(
                        f"模型 '{model}' 不支持音色 '{voice}'。可选音色: {', '.join(valid_voices)}"
                    )
                user_msg = args.user_msg
                is_voicedesign = False

        api_key = get_api_key()
        result = synthesize_detailed(
            text=args.text,
            voice=voice,
            model=model,
            api_key=api_key,
            style=args.style,
            user_msg=user_msg,
            fmt=args.format,
            max_retries=args.max_retries,
            is_voicedesign=is_voicedesign,
            region=args.region,
            is_voice_clone=is_voice_clone,
            optimize_text_preview=args.optimize_text_preview,
            stream=args.stream,
            wrap_wav=(output_path.suffix.lower() == ".wav"),
        )
        write_audio_atomic(output_path, result.audio_bytes)
        if result.final_text_preview:
            print(f"[MiMo TTS] 优化后试听文本: {result.final_text_preview}", file=sys.stderr)
    except MimoTtsError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"已保存 {len(result.audio_bytes)} 字节 → {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
