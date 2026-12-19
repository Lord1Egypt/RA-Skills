"""detect.audio：静音、响度、削波与音频事实统计。"""

from __future__ import annotations

import argparse
import math
import re
from typing import Any

import numpy as np

from ..contracts import round_score, round_time
from ..defaults import (
    AUDIO_CLIP_DBFS,
    AUDIO_CLIP_SAMPLE_RATE,
    AUDIO_CLIP_WINDOW_SECONDS,
    SILENCE_MIN_SECONDS,
    SILENCE_NOISE_DB,
)
from ..errors import SegError
from ..ffmpeg import ffmpeg_exe
from ..process import binary_process_stream, run_text
from .common import (
    add_detect_parser,
    build_evidence,
    build_media_meta,
    cfg_float,
    get_config,
    make_interval,
    resolve_range,
    save_evidence,
)

_SILENCE_START_RE = re.compile(r"silence_start:[ \t]*(-?[0-9.]+)")
_SILENCE_END_RE = re.compile(r"silence_end:[ \t]*(-?[0-9.]+)")
_INTEGRATED_RE = re.compile(r"I:[ \t]*(-?[0-9.]+)\s*LUFS")
_MEAN_VOLUME_RE = re.compile(r"mean_volume:[ \t]*(-?[0-9.]+)\s*dB")
_MAX_VOLUME_RE = re.compile(r"max_volume:[ \t]*(-?[0-9.]+)\s*dB")


def _range_args(source: str, range_pair: tuple[float, float]) -> list[str]:
    start, end = range_pair
    args: list[str] = []
    if start > 1e-9:
        args.extend(["-ss", f"{start:.3f}"])
    args.extend(["-i", source, "-t", f"{max(0.0, end - start):.3f}"])
    return args


def _slice_audio_args(source: str, range_pair: tuple[float, float]) -> list[str]:
    start, end = range_pair
    args: list[str] = []
    if start > 1e-9:
        args.extend(["-ss", f"{start:.3f}"])
    args.extend(["-i", source, "-t", f"{max(0.0, end - start):.3f}"])
    return args


def _run_filter(meta: dict[str, Any], range_pair: tuple[float, float], audio_filter: str) -> str:
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-loglevel", "info"]
    cmd.extend(_range_args(meta["source"], range_pair))
    cmd.extend(["-vn", "-af", audio_filter, "-f", "null", "-"])
    result = run_text(cmd)
    if result.returncode != 0:
        raise SegError(
            "DETECT_FAILED",
            f"音频分析失败（{audio_filter.split('=')[0]}，退出码 {result.returncode}）",
            hint="确认源文件包含可解码的音轨；可先用 media.audio-extract 提取音频",
            details={"source": meta["source"], "stderr": result.stderr.strip()[-800:]},
        )
    return result.stderr + "\n" + result.stdout


def _parse_silence(output: str, range_start: float, range_end: float) -> list[tuple[float, float]]:
    duration = max(0.0, range_end - range_start)
    events: list[tuple[str, float]] = []
    for line in output.splitlines():
        start_match = _SILENCE_START_RE.search(line)
        if start_match:
            events.append(("start", float(start_match.group(1))))
            continue
        end_match = _SILENCE_END_RE.search(line)
        if end_match:
            events.append(("end", float(end_match.group(1))))
    intervals: list[tuple[float, float]] = []
    open_start: float | None = None
    for kind, value in events:
        local = max(0.0, min(duration, value))
        if kind == "start":
            if open_start is None:
                open_start = local
        elif open_start is not None:
            end = max(open_start, local)
            if end - open_start > 1e-6:
                intervals.append((round_time(range_start + open_start), round_time(range_start + end)))
            open_start = None
    if open_start is not None and duration > open_start + 1e-6:
        intervals.append((round_time(range_start + open_start), round_time(range_start + duration)))
    return intervals


def _parse_volume(output: str) -> tuple[float | None, float | None, float | None]:
    integrated_matches = _INTEGRATED_RE.findall(output)
    loudness = float(integrated_matches[-1]) if integrated_matches else None
    mean_match = _MEAN_VOLUME_RE.search(output)
    max_match = _MAX_VOLUME_RE.search(output)
    mean_volume = float(mean_match.group(1)) if mean_match else None
    max_volume = float(max_match.group(1)) if max_match else None
    return loudness, mean_volume, max_volume


def _read_clipping_flags(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    window_bytes: int,
    threshold_int: int,
) -> list[bool]:
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-loglevel", "error"]
    cmd.extend(_slice_audio_args(meta["source"], range_pair))
    cmd.extend(
        [
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(AUDIO_CLIP_SAMPLE_RATE),
            "-f",
            "s16le",
            "-acodec",
            "pcm_s16le",
            "pipe:1",
        ]
    )
    flags: list[bool] = []
    with binary_process_stream(cmd) as stream:
        while True:
            raw = stream.read_exact(window_bytes)
            if not raw:
                break
            usable = len(raw) - (len(raw) % 2)
            if usable <= 0:
                break
            samples = np.frombuffer(raw[:usable], dtype="<i2")
            peak = int(np.max(np.abs(samples.astype(np.int32)))) if samples.size else 0
            flags.append(peak >= threshold_int)
            if len(raw) < window_bytes:
                break
        returncode, stderr_text = stream.finish()
    if returncode != 0:
        raise SegError(
            "DETECT_FAILED",
            f"削波分析失败（退出码 {returncode}）",
            hint="确认源文件包含可解码的音轨",
            details={"source": meta["source"], "stderr": stderr_text.strip()[-800:]},
        )
    return flags


def _clip_flags_to_intervals(
    flags: list[bool],
    range_pair: tuple[float, float],
) -> list[tuple[float, float]]:
    range_start, range_end = range_pair
    duration = max(0.0, range_end - range_start)
    intervals: list[tuple[float, float]] = []
    run_start: int | None = None
    for index, flagged in enumerate(flags):
        if index * AUDIO_CLIP_WINDOW_SECONDS >= duration - 1e-9:
            break
        if flagged and run_start is None:
            run_start = index
        elif not flagged and run_start is not None:
            start = range_start + run_start * AUDIO_CLIP_WINDOW_SECONDS
            end = min(range_end, range_start + index * AUDIO_CLIP_WINDOW_SECONDS)
            if end - start > 1e-6:
                intervals.append((round_time(start), round_time(end)))
            run_start = None
    if run_start is not None:
        start = range_start + run_start * AUDIO_CLIP_WINDOW_SECONDS
        end = min(range_end, range_start + len(flags) * AUDIO_CLIP_WINDOW_SECONDS)
        if end - start > 1e-6:
            intervals.append((round_time(start), round_time(end)))
    return intervals


def _detect_clipping(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    clip_dbfs: float,
) -> list[tuple[float, float]]:
    window_samples = max(1, int(round(AUDIO_CLIP_WINDOW_SECONDS * AUDIO_CLIP_SAMPLE_RATE)))
    window_bytes = window_samples * 2
    threshold = min(1.0, max(0.0, 10.0 ** (clip_dbfs / 20.0)))
    threshold_int = max(1, int(math.floor(threshold * 32767.0)))
    flags = _read_clipping_flags(meta, range_pair, window_bytes, threshold_int)
    return _clip_flags_to_intervals(flags, range_pair)


def analyze_audio(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    stats_audio: dict[str, Any] = {
        "available": False,
        "loudness_lufs": None,
        "mean_volume_db": None,
        "max_volume_db": None,
        "non_silent_ratio": None,
    }
    if not meta["has_audio"]:
        if meta["media_type"] == "image":
            raise SegError(
                "INPUT_INVALID",
                "输入是图片，不能进行音频检测",
                hint="传入视频或音频文件",
                details={"source": meta["source"], "media_type": meta["media_type"]},
            )
        return [], {"audio": stats_audio}, ["无音轨可用，音频统计数值为 null"]
    silence_db = cfg_float(config, "detect.audio.silence_noise_db", SILENCE_NOISE_DB)
    silence_min = cfg_float(config, "detect.audio.silence_min_seconds", SILENCE_MIN_SECONDS)
    clip_dbfs = cfg_float(config, "detect.audio.clip_dbfs", AUDIO_CLIP_DBFS)
    range_start, range_end = range_pair
    duration = max(0.0, range_end - range_start)

    silence_output = _run_filter(
        meta,
        range_pair,
        f"silencedetect=noise={silence_db:g}dB:d={silence_min:g}",
    )
    silence_intervals = _parse_silence(silence_output, range_start, range_end)

    loudness_output = _run_filter(meta, range_pair, "ebur128=peak=none")
    loudness, _lb_mean, _lb_max = _parse_volume(loudness_output)

    volume_output = _run_filter(meta, range_pair, "volumedetect")
    _vb_loud, mean_volume, max_volume = _parse_volume(volume_output)

    clipping_intervals = _detect_clipping(meta, range_pair, clip_dbfs)
    silence_total = sum(end - start for start, end in silence_intervals)
    non_silent_ratio = 0.0 if duration <= 0 else max(0.0, min(1.0, 1.0 - silence_total / duration))

    stats_audio = {
        "available": True,
        "loudness_lufs": round(loudness, 2) if loudness is not None else None,
        "mean_volume_db": round(mean_volume, 2) if mean_volume is not None else None,
        "max_volume_db": round(max_volume, 2) if max_volume is not None else None,
        "non_silent_ratio": round_score(non_silent_ratio),
    }
    items: list[dict[str, Any]] = []
    for start, end in silence_intervals:
        items.append(make_interval("silence", start, end, score=None, data={}))
    for start, end in clipping_intervals:
        items.append(make_interval("clipping", start, end, score=None, data={}))
    warnings: list[str] = []
    if loudness is None:
        warnings.append("未能从 ebur128 输出解析积分响度，loudness_lufs 为 null")
    if mean_volume is None or max_volume is None:
        warnings.append("未能从 volumedetect 输出解析音量，相关字段为 null")
    return items, {"audio": stats_audio}, warnings


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "audio", "检测静音/削波并统计响度", allow_audio=True)
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    items, stats_extra, warnings = analyze_audio(meta, range_pair, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["audio"],
        items,
        stats_extra=stats_extra,
        warnings=warnings,
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
