"""media.fade：给视频/音频添加淡入淡出。"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import FADE_AUDIO_IN, FADE_AUDIO_OUT, FADE_COLOR, FADE_VIDEO_IN, FADE_VIDEO_OUT
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary
from .reframe import _parse_color
from .watermark import _base_video_args


def _nonneg(value: float, name: str) -> float:
    if not math.isfinite(value) or value < 0:
        raise SegError("USAGE_INVALID", f"{name} 必须是非负有限数：{value}", details={"value": value})
    return float(value)


def _fade_filters(prefix: str, in_d: float, out_d: float, duration: float, *, color: str | None = None) -> list[str]:
    filters: list[str] = []
    if in_d > 0:
        if prefix == "fade":
            filters.append(f"fade=t=in:st=0:d={in_d:g}")
        else:
            filters.append(f"afade=t=in:st=0:d={in_d:g}")
    if out_d > 0:
        start = max(0.0, duration - out_d)
        if prefix == "fade":
            filters.append(f"fade=t=out:st={start:g}:d={out_d:g}:color={color}")
        else:
            filters.append(f"afade=t=out:st={start:g}:d={out_d:g}")
    return filters


def _validate_durations(
    video_in: float, video_out: float, audio_in: float, audio_out: float, duration: float
) -> tuple[float, float, float, float]:
    values = (
        _nonneg(video_in, "--video-in"),
        _nonneg(video_out, "--video-out"),
        _nonneg(audio_in, "--audio-in"),
        _nonneg(audio_out, "--audio-out"),
    )
    if all(value == 0 for value in values):
        raise SegError("USAGE_INVALID", "至少需要一项大于 0 的淡入/淡出时长")
    if values[0] + values[1] > duration + 0.001:
        raise SegError(
            "INPUT_RANGE",
            "视频淡入+淡出时长超过源视频时长",
            hint=f"确保 --video-in + --video-out <= {duration:.3f}",
            details={"video_in": values[0], "video_out": values[1], "duration": duration},
        )
    if values[2] + values[3] > duration + 0.001:
        raise SegError(
            "INPUT_RANGE",
            "音频淡入+淡出时长超过源视频时长",
            hint=f"确保 --audio-in + --audio-out <= {duration:.3f}",
            details={"audio_in": values[2], "audio_out": values[3], "duration": duration},
        )
    return values


def _build_args(
    video: Path,
    tmp: Path,
    *,
    video_in: float,
    video_out: float,
    audio_in: float,
    audio_out: float,
    has_audio_fade: bool,
    has_audio: bool,
    duration: float,
    color_value: str,
) -> list[str]:
    args: list[str] = ["-i", str(video.resolve())]
    has_video_fade = video_in > 0 or video_out > 0
    if has_video_fade:
        vf = ",".join(_fade_filters("fade", video_in, video_out, duration, color=color_value))
        args.extend(["-vf", vf])
        if has_audio and has_audio_fade:
            af = ",".join(_fade_filters("afade", audio_in, audio_out, duration))
            args.extend(["-af", af])
        args.extend(["-map", "0:v:0"])
        if has_audio:
            args.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"])
        else:
            args.append("-an")
        args.extend(_base_video_args(tmp))
    else:
        af = ",".join(_fade_filters("afade", audio_in, audio_out, duration))
        args.extend(["-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k"])
        args.extend(["-sn", "-dn", "-y", str(tmp.resolve())])
    return args


def fade_video(
    video_value: str | Path,
    out_value: str | Path,
    *,
    video_in: float = FADE_VIDEO_IN,
    video_out: float = FADE_VIDEO_OUT,
    color: str = FADE_COLOR,
    audio_in: float = FADE_AUDIO_IN,
    audio_out: float = FADE_AUDIO_OUT,
    force: bool = False,
) -> dict[str, Any]:
    video = Path(video_value)
    probe = build_probe(video)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可做淡入淡出",
            hint="传入视频文件",
            details={"source": abs_path(video), "media_type": probe.get("media_type")},
        )
    raw_duration = probe.get("duration")
    if not isinstance(raw_duration, (int, float)) or float(raw_duration) <= 0:
        raise SegError("INPUT_INVALID", "源视频缺少有效时长，无法计算淡出起点", details={"source": abs_path(video)})
    duration = float(raw_duration)
    vi, vo, ai, ao = _validate_durations(video_in, video_out, audio_in, audio_out, duration)
    color_value = _parse_color(color)
    has_video_fade = vi > 0 or vo > 0
    has_audio_fade = ai > 0 or ao > 0
    has_audio = bool(probe.get("has_audio"))
    warnings: list[str] = []
    if has_audio_fade and not has_audio:
        if not has_video_fade:
            raise SegError(
                "NO_AUDIO",
                "源视频没有音轨，无法做音频淡入淡出",
                hint="只做视频淡入淡出（--video-in/--video-out），或先确认源文件含音轨",
                details={"source": abs_path(video)},
            )
        warnings.append("源视频没有音轨，已忽略音频淡入淡出，仅处理视频")
        has_audio_fade = False
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    try:
        args = _build_args(
            video,
            tmp,
            video_in=vi,
            video_out=vo,
            audio_in=ai,
            audio_out=ao,
            has_audio_fade=has_audio_fade,
            has_audio=has_audio,
            duration=duration,
            color_value=color_value,
        )
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "淡入淡出处理失败",
                hint="确认 FFmpeg 支持 fade/afade（运行 `ops doctor`）且输出容器与编码兼容",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        out_duration = out_probe.get("duration")
        if isinstance(out_duration, (int, float)) and abs(float(out_duration) - duration) > 0.3:
            warnings.append(f"输出时长 {float(out_duration):.3f}s 与源时长 {duration:.3f}s 不一致，请抽查")
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "video_in": round_time(vi),
        "video_out": round_time(vo),
        "color": color,
        "audio_in": round_time(ai),
        "audio_out": round_time(ao),
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("fade", help="给视频/音频添加淡入淡出")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument("--video-in", type=float, default=FADE_VIDEO_IN, help="视频淡入时长（秒，默认 0）")
    parser.add_argument("--video-out", type=float, default=FADE_VIDEO_OUT, help="视频淡出时长（秒，默认 0）")
    parser.add_argument("--color", default=FADE_COLOR, help="视频淡变颜色：颜色名或 #RRGGBB（默认 black）")
    parser.add_argument("--audio-in", type=float, default=FADE_AUDIO_IN, help="音频淡入时长（秒，默认 0）")
    parser.add_argument("--audio-out", type=float, default=FADE_AUDIO_OUT, help="音频淡出时长（秒，默认 0）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return fade_video(
        args.source,
        args.out,
        video_in=args.video_in,
        video_out=args.video_out,
        color=args.color,
        audio_in=args.audio_in,
        audio_out=args.audio_out,
        force=args.force,
    )
