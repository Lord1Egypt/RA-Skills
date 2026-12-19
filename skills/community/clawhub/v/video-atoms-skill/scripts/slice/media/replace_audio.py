"""media.replace-audio：用新音频替换视频音轨，或与原声混合。"""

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
    success_envelope,
    temp_output_path,
)
from ..defaults import REPLACE_AUDIO_FADE_IN, REPLACE_AUDIO_FADE_OUT, REPLACE_AUDIO_MODE
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary

_MODES = ("replace", "mix")
_NORMALIZE_FILTER = "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000"


def _check_volume(value: float, name: str) -> float:
    if not math.isfinite(value) or value < 0:
        raise SegError("USAGE_INVALID", f"{name} 必须是非负有限数字：{value}", details={"value": value})
    return float(value)


def _new_audio_chain(
    *,
    new_volume: float,
    normalize: bool,
    fade_in: float,
    fade_out: float,
    duration: float,
    dur_text: str,
    loop: bool,
) -> str:
    parts: list[str] = []
    if loop:
        parts.extend([f"atrim=duration={dur_text}", "asetpts=PTS-STARTPTS"])
        if normalize:
            parts.append(_NORMALIZE_FILTER)
        parts.append(f"volume={new_volume:g}")
    else:
        if normalize:
            parts.append(_NORMALIZE_FILTER)
        parts.extend([f"volume={new_volume:g}", "apad", f"atrim=duration={dur_text}", "asetpts=PTS-STARTPTS"])
    if fade_in > 0:
        parts.append(f"afade=t=in:st=0:d={fade_in:g}")
    if fade_out > 0:
        parts.append(f"afade=t=out:st={max(0.0, duration - fade_out):g}:d={fade_out:g}")
    return ",".join(parts)


def _filter_graph(
    mode: str,
    *,
    original_volume: float,
    new_volume: float,
    normalize: bool,
    fade_in: float,
    fade_out: float,
    duration: float,
    dur_text: str,
    loop: bool,
) -> str:
    chain = _new_audio_chain(
        new_volume=new_volume,
        normalize=normalize,
        fade_in=fade_in,
        fade_out=fade_out,
        duration=duration,
        dur_text=dur_text,
        loop=loop,
    )
    if mode == "replace":
        return f"[1:a:0]{chain}[outa]"
    return (
        f"[0:a:0]volume={original_volume:g}[a0];"
        f"[1:a:0]{chain}[a1];"
        f"[a0][a1]amix=inputs=2:duration=longest:normalize=0,"
        f"atrim=duration={dur_text},asetpts=PTS-STARTPTS[outa]"
    )


def replace_audio(
    video_value: str | Path,
    audio_value: str | Path,
    out_value: str | Path,
    *,
    mode: str = REPLACE_AUDIO_MODE,
    original_volume: float = 1.0,
    new_volume: float = 1.0,
    fade_in: float = REPLACE_AUDIO_FADE_IN,
    fade_out: float = REPLACE_AUDIO_FADE_OUT,
    loop: bool = False,
    normalize: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    if mode not in _MODES:
        raise SegError("USAGE_INVALID", f"不支持的音轨模式：{mode}", hint=f"可选：{', '.join(_MODES)}")
    original_volume = _check_volume(original_volume, "--original-volume")
    new_volume = _check_volume(new_volume, "--new-volume")
    fade_in = _check_volume(fade_in, "--fade-in")
    fade_out = _check_volume(fade_out, "--fade-out")
    video = Path(video_value)
    audio = Path(audio_value)
    probe = build_probe(video)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可替换/混合音轨",
            hint="传入视频文件",
            details={"source": abs_path(video), "media_type": probe.get("media_type")},
        )
    audio_probe = build_probe(audio)
    if not audio_probe.get("has_audio"):
        raise SegError(
            "NO_AUDIO",
            f"音频输入没有音轨：{audio.name}",
            hint="换一个带音轨的音频/视频文件作为 --audio",
            details={"audio": abs_path(audio), "media_type": audio_probe.get("media_type")},
        )
    duration = probe.get("duration")
    if duration is None:
        raise SegError(
            "INPUT_INVALID",
            "无法获取视频时长，不能对齐替换后的音轨",
            hint="先 media.transcode 规范化源视频后再试",
            details={"source": abs_path(video)},
        )
    if fade_in + fade_out > float(duration) + 0.001:
        raise SegError(
            "INPUT_RANGE",
            "淡入+淡出时长超过源视频时长",
            hint=f"确保 --fade-in + --fade-out <= {float(duration):.3f}",
            details={"fade_in": fade_in, "fade_out": fade_out, "duration": float(duration)},
        )
    warnings: list[str] = []
    effective_mode = mode
    source_has_audio = bool(probe.get("has_audio"))
    if mode == "mix" and not source_has_audio:
        effective_mode = "replace"
        warnings.append("源视频无音轨，mix 已退化为用新音频替换")
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    dur_text = f"{float(duration):.3f}"
    filter_complex = _filter_graph(
        effective_mode,
        original_volume=original_volume,
        new_volume=new_volume,
        normalize=normalize,
        fade_in=fade_in,
        fade_out=fade_out,
        duration=float(duration),
        dur_text=dur_text,
        loop=loop,
    )
    args: list[str] = ["-i", str(video.resolve())]
    if loop:
        args.extend(["-stream_loop", "-1"])
    args.extend(
        [
            "-i",
            str(audio.resolve()),
            "-filter_complex",
            filter_complex,
            "-map",
            "0:v:0",
            "-map",
            "[outa]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-sn",
            "-dn",
            "-y",
            str(tmp.resolve()),
        ]
    )
    try:
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "音轨替换/混合失败",
                hint="确认源视频编码与输出扩展名兼容（必要时先 media.transcode 规范化为 H.264/AAC），音频输入可解码",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        out_duration = out_probe.get("duration")
        if isinstance(out_duration, (int, float)) and abs(float(out_duration) - float(duration)) > 0.3:
            warnings.append(f"输出时长 {float(out_duration):.3f}s 与源视频时长 {float(duration):.3f}s 不一致，请抽查")
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    return success_envelope(
        out=abs_path(out),
        summary={
            "mode": effective_mode,
            "requested_mode": mode,
            "source_has_audio": source_has_audio,
            "original_volume": original_volume,
            "new_volume": new_volume,
            "fade_in": fade_in,
            "fade_out": fade_out,
            "loop": bool(loop),
            "normalize": bool(normalize),
            "audio": abs_path(audio),
            "probe": probe_summary(out_probe),
        },
        warnings=warnings,
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("replace-audio", help="替换视频音轨或与新音频混合（可淡变/循环/归一）")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--audio", required=True, help="新音频文件路径（音频或带音轨的视频）")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument(
        "--mode", choices=list(_MODES), default=REPLACE_AUDIO_MODE, help="replace 替换原音轨（默认）或 mix 混合"
    )
    parser.add_argument("--original-volume", type=float, default=1.0, help="mix 时原声音量倍率")
    parser.add_argument("--new-volume", type=float, default=1.0, help="新音频音量倍率")
    parser.add_argument("--fade-in", type=float, default=REPLACE_AUDIO_FADE_IN, help="新音频淡入时长（秒）")
    parser.add_argument("--fade-out", type=float, default=REPLACE_AUDIO_FADE_OUT, help="新音频淡出时长（秒）")
    parser.add_argument("--loop", action="store_true", help="循环新音频铺满视频时长")
    parser.add_argument("--normalize", action="store_true", help="先对新音频做响度归一（-16 LUFS/TP -1.5）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return replace_audio(
        args.source,
        args.audio,
        args.out,
        mode=args.mode,
        original_volume=args.original_volume,
        new_volume=args.new_volume,
        fade_in=args.fade_in,
        fade_out=args.fade_out,
        loop=args.loop,
        normalize=args.normalize,
        force=args.force,
    )
