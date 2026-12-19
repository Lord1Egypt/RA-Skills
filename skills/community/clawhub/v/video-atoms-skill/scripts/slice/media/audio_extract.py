"""media.audio-extract：提取单声道 PCM WAV（16k 或 48k）。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    parse_range,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import AUDIO_FORMAT
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe

_SAMPLE_RATES = {"wav16k": 16000, "wav48k": 48000}


def _resolve_audio_spec(args: argparse.Namespace, probe: dict[str, Any]) -> tuple[int, int, list[str]]:
    streams = probe.get("audio", {}).get("streams", [])
    first: dict[str, Any] = streams[0] if streams else {}
    warnings: list[str] = []
    if args.format == "original":
        raw_rate = first.get("sample_rate")
        if isinstance(raw_rate, (int, float)) and raw_rate > 0:
            sample_rate = int(raw_rate)
        else:
            sample_rate = 48000
            warnings.append("无法读取源音轨采样率，original 已按 48000Hz 输出")
        raw_channels = first.get("channels")
        source_channels = int(raw_channels) if isinstance(raw_channels, (int, float)) and raw_channels >= 1 else 1
        channels_value = 1 if args.channels == "mono" else 2 if args.channels == "stereo" else source_channels
    else:
        sample_rate = _SAMPLE_RATES[args.format]
        channels_value = 2 if args.channels == "stereo" else 1
    return sample_rate, channels_value, warnings


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("audio-extract", help="提取 WAV 音频（可原采样率/立体声）")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出 wav 路径")
    parser.add_argument(
        "--format",
        choices=["wav16k", "wav48k", "original"],
        default=AUDIO_FORMAT,
        help="输出规格：wav16k/wav48k 或 original（保留源采样率）",
    )
    parser.add_argument(
        "--channels",
        choices=["mono", "stereo"],
        default=None,
        help="输出声道（默认 wav16k/wav48k 为 mono，original 沿用源声道）",
    )
    parser.add_argument("--range", help="可选时间窗口 start:end（秒）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source)
    probe = build_probe(source)
    if not probe["has_audio"]:
        raise SegError(
            "NO_AUDIO",
            "源文件没有音轨，无法提取音频",
            hint="确认源视频包含音频流；无声视频无法提取音频",
            details={"source": abs_path(source)},
        )
    duration = probe.get("duration")
    start = 0.0
    end: float | None = float(duration) if duration is not None else None
    if args.range:
        start, end_range = parse_range(args.range)
        if duration is not None and end_range > float(duration) + 0.001:
            raise SegError(
                "INPUT_RANGE",
                f"--range 超出媒体时长：{args.range}",
                hint=f"确保 0 <= start < end <= {float(duration):.3f}",
                details={"duration": duration, "range": [start, end_range]},
            )
        end = min(end_range, float(duration)) if duration is not None else end_range
    out = Path(args.out)
    ensure_output_absent(out, args.force)
    sample_rate, channels_value, warnings = _resolve_audio_spec(args, probe)
    tmp = temp_output_path(out)
    try:
        ffmpeg_args: list[str] = ["-i", str(source)]
        if args.range:
            assert end is not None
            ffmpeg_args.extend(["-ss", f"{start:.6f}", "-t", f"{end - start:.6f}"])
        ffmpeg_args.extend(
            [
                "-vn",
                "-sn",
                "-dn",
                "-ac",
                str(channels_value),
                "-ar",
                str(sample_rate),
                "-c:a",
                "pcm_s16le",
                "-f",
                "wav",
                "-y",
                str(tmp),
            ]
        )
        cp = run_ffmpeg(ffmpeg_args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "INPUT_INVALID",
                "音频提取失败",
                hint="确认源文件音轨可解码",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    return success_envelope(
        out=abs_path(out),
        summary={
            "format": args.format,
            "sample_rate": sample_rate,
            "channels": channels_value,
            "duration": out_probe.get("duration"),
            "range": [round_time(start), round_time(end)] if end is not None else None,
        },
        warnings=warnings,
    )
