"""media.normalize-audio：响度归一（loudnorm）或峰值归一（peak），输出视频流拷贝或 WAV。"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Any

from ..contracts import abs_path, cleanup_temp, ensure_output_absent, replace_temp, success_envelope, temp_output_path
from ..defaults import (
    NORMALIZE_LRA,
    NORMALIZE_MODE,
    NORMALIZE_TARGET_LUFS,
    NORMALIZE_TARGET_PEAK_DB,
    NORMALIZE_TRUE_PEAK,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary

_MAX_VOLUME_RE = re.compile(r"max_volume:[ \t]*(-?\d+(?:\.\d+)?)[ \t]*dB")
_SILENCE_PEAK_DB = -90.0


def _measure_peak_db(source: Path) -> float | None:
    cp = run_ffmpeg(
        ["-i", str(source.resolve()), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
        loglevel="info",
    )
    if cp.returncode != 0:
        raise SegError(
            "MEDIA_FAILED",
            "峰值检测失败（volumedetect）",
            hint="确认音频流可解码且 FFmpeg 支持 volumedetect 滤镜（运行 `ops doctor`）",
            details={"stderr": cp.stderr.strip()[-1000:]},
        )
    matches = _MAX_VOLUME_RE.findall(cp.stderr)
    if not matches:
        return None
    return float(matches[-1])


def _check_range(name: str, value: float, low: float, high: float) -> None:
    if not math.isfinite(value) or value < low or value > high:
        raise SegError("USAGE_INVALID", f"{name} 必须在 {low} 到 {high} 之间：{value}", details={"value": value})


def normalize_audio(
    source_value: str | Path,
    out_value: str | Path,
    *,
    mode: str = NORMALIZE_MODE,
    target_lufs: float = NORMALIZE_TARGET_LUFS,
    true_peak: float = NORMALIZE_TRUE_PEAK,
    lra: float = NORMALIZE_LRA,
    target_peak_db: float = NORMALIZE_TARGET_PEAK_DB,
    force: bool = False,
) -> dict[str, Any]:
    if mode not in ("loudnorm", "peak"):
        raise SegError("USAGE_INVALID", f"不支持的 --mode：{mode}", hint="可选：loudnorm、peak")
    _check_range("--target-lufs", target_lufs, -70.0, -5.0)
    _check_range("--true-peak", true_peak, -9.0, 0.0)
    _check_range("--lra", lra, 1.0, 50.0)
    _check_range("--target-peak-db", target_peak_db, -30.0, 0.0)
    source = Path(source_value)
    probe = build_probe(source)
    if not probe.get("has_audio"):
        raise SegError(
            "NO_AUDIO",
            "输入不含音轨，无法做响度归一",
            hint="传入含音轨的视频或音频文件",
            details={"source": abs_path(source), "media_type": probe.get("media_type")},
        )
    out = Path(out_value)
    wav_out = out.suffix.lower() == ".wav"
    is_video = probe.get("media_type") == "video"
    if not is_video and not wav_out:
        raise SegError("USAGE_INVALID", "音频输入仅支持输出 .wav 文件", hint="把 --out 改为 .wav 结尾")
    output_format = "video" if is_video and not wav_out else "wav"
    ensure_output_absent(out, force)
    warnings: list[str] = []
    measured_peak_db: float | None = None
    applied_gain_db: float | None = None
    audio_filter: str | None
    if mode == "loudnorm":
        audio_filter = f"loudnorm=I={target_lufs:g}:TP={true_peak:g}:LRA={lra:g},aresample=48000"
    else:
        measured = _measure_peak_db(source)
        if measured is None or measured <= _SILENCE_PEAK_DB:
            warnings.append("音频峰值不可测（可能为静音），保持原电平未调整")
            audio_filter = None
            measured_peak_db = round(measured, 2) if measured is not None else None
        else:
            gain = target_peak_db - measured
            audio_filter = f"volume={gain:.2f}dB"
            measured_peak_db = round(measured, 2)
            applied_gain_db = round(gain, 2)
    tmp = temp_output_path(out)
    try:
        args: list[str] = ["-i", str(source.resolve())]
        if output_format == "video":
            args.extend(["-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy"])
            if audio_filter is not None:
                args.extend(["-af", audio_filter])
            args.extend(["-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
        else:
            args.extend(["-vn", "-map", "0:a:0"])
            if audio_filter is not None:
                args.extend(["-af", audio_filter])
            args.extend(["-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", "-f", "wav"])
        args.extend(["-sn", "-dn", "-y", str(tmp.resolve())])
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "响度归一失败",
                hint=(
                    "确认音频可解码、FFmpeg 支持 loudnorm/volumedetect（运行 `ops doctor`）；"
                    "视频流拷贝失败时先转码为 H.264/AAC 再试"
                ),
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        if output_format == "video":
            src_duration = probe.get("duration")
            out_duration = out_probe.get("duration")
            if (
                isinstance(src_duration, (int, float))
                and isinstance(out_duration, (int, float))
                and abs(float(out_duration) - float(src_duration)) > 0.3
            ):
                warnings.append(
                    f"输出时长 {float(out_duration):.3f}s 与源时长 {float(src_duration):.3f}s 不一致，请抽查"
                )
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "mode": mode,
        "output_format": output_format,
        "target_lufs": target_lufs if mode == "loudnorm" else None,
        "true_peak": true_peak if mode == "loudnorm" else None,
        "lra": lra if mode == "loudnorm" else None,
        "target_peak_db": target_peak_db if mode == "peak" else None,
        "measured_peak_db": measured_peak_db,
        "applied_gain_db": applied_gain_db,
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("normalize-audio", help="音频响度归一（loudnorm）或峰值归一（peak）")
    parser.add_argument("source", help="源视频或音频路径")
    parser.add_argument("--out", required=True, help="输出路径（视频流拷贝时 mp4，或 .wav）")
    parser.add_argument(
        "--mode", choices=["loudnorm", "peak"], default=NORMALIZE_MODE, help="归一模式（默认 loudnorm）"
    )
    parser.add_argument(
        "--target-lufs", type=float, default=NORMALIZE_TARGET_LUFS, help="loudnorm 目标响度（-70 到 -5，默认 -16）"
    )
    parser.add_argument(
        "--true-peak", type=float, default=NORMALIZE_TRUE_PEAK, help="loudnorm 真峰值上限（-9 到 0，默认 -1.5）"
    )
    parser.add_argument("--lra", type=float, default=NORMALIZE_LRA, help="loudnorm 响度范围（1 到 50，默认 11）")
    parser.add_argument(
        "--target-peak-db",
        type=float,
        default=NORMALIZE_TARGET_PEAK_DB,
        help="peak 目标峰值 dB（-30 到 0，默认 -1.0）",
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return normalize_audio(
        args.source,
        args.out,
        mode=args.mode,
        target_lufs=args.target_lufs,
        true_peak=args.true_peak,
        lra=args.lra,
        target_peak_db=args.target_peak_db,
        force=args.force,
    )
