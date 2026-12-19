"""media.inspect：按时间点/区间抽取确定性画面与音频信号摘要。"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Any

from ..contracts import (
    ensure_output_absent,
    parse_range,
    round_score,
    round_time,
    success_envelope,
    write_json,
)
from ..defaults import INSPECT_STEP, SILENCE_MIN_SECONDS, SILENCE_NOISE_DB
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .common import classify_motion, extract_frame_image, frame_diff, frame_metrics, image_to_gray
from .probe import build_probe

_SILENCE_START_RE = re.compile(r"silence_start:[ \t]*(-?\d+(?:\.\d+)?)")
_SILENCE_END_RE = re.compile(r"silence_end:[ \t]*(-?\d+(?:\.\d+)?)")
_MAX_VOLUME_RE = re.compile(r"max_volume:[ \t]*(-?\d+(?:\.\d+)?)[ \t]*dB")


def _audio_analysis(
    source: Path,
    has_audio: bool,
    start: float,
    end: float,
) -> tuple[float | None, list[tuple[float, float]]]:
    if not has_audio or end <= start:
        return None, []
    duration = end - start
    cp = run_ffmpeg(
        [
            "-ss",
            f"{start:.3f}",
            "-t",
            f"{duration:.3f}",
            "-i",
            str(source),
            "-af",
            f"silencedetect=noise={SILENCE_NOISE_DB}dB:d={SILENCE_MIN_SECONDS},volumedetect",
            "-f",
            "null",
            "-",
        ],
        loglevel="info",
    )
    if cp.returncode != 0:
        return None, []
    max_volume: float | None = None
    match = _MAX_VOLUME_RE.search(cp.stderr)
    if match is not None:
        max_volume = round_time(float(match.group(1)))
    intervals: list[tuple[float, float]] = []
    current_start: float | None = None
    for line in cp.stderr.splitlines():
        start_match = _SILENCE_START_RE.search(line)
        if start_match is not None:
            current_start = float(start_match.group(1))
            continue
        end_match = _SILENCE_END_RE.search(line)
        if end_match is not None and current_start is not None:
            intervals.append((start + current_start, start + float(end_match.group(1))))
            current_start = None
    if current_start is not None:
        intervals.append((start + current_start, end))
    return max_volume, intervals


def _parse_at_times(text: str, duration: float) -> list[float]:
    parts = [item.strip() for item in text.split(",")]
    if not parts or any(not item for item in parts):
        raise SegError("USAGE_INVALID", f"--at 时间列表无效：{text}", hint="使用逗号分隔秒数，例如 0,1.5,3")
    times: list[float] = []
    for item in parts:
        try:
            value = float(item)
        except ValueError as exc:
            raise SegError(
                "USAGE_INVALID", f"--at 时间必须是数字：{item}", hint="例如 0,1.5,3", details={"value": item}
            ) from exc
        if not math.isfinite(value) or value < 0 or value >= duration:
            raise SegError(
                "INPUT_RANGE",
                f"采样时间超出范围：{item}",
                hint=f"确保 0 <= t < {duration:.3f}",
                details={"value": item, "duration": duration},
            )
        times.append(round_time(value))
    return times


def _range_times(start: float, end: float) -> list[float]:
    times: list[float] = []
    t = start
    index = 0
    while t < end - 1e-9:
        times.append(round_time(t))
        index += 1
        t = round(start + index * INSPECT_STEP, 6)
    if not times:
        times.append(round_time(start))
    return times


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("inspect", help="按时间点或区间检查画面与音频摘要")
    parser.add_argument("source", help="视频文件路径")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--at", help="逗号分隔的采样时间点（秒）")
    group.add_argument("--range", help="采样区间 start:end（秒）")
    parser.add_argument("--out", help="可选 inspect.json 输出路径")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source)
    probe = build_probe(source)
    if probe["media_type"] != "video":
        raise SegError(
            "INPUT_INVALID",
            "media.inspect 仅支持视频文件",
            hint="传入视频或代理文件",
            details={"path": str(source), "media_type": probe["media_type"]},
        )
    duration = probe.get("duration")
    if duration is None or duration <= 0:
        raise SegError("INPUT_RANGE", "源视频时长不可用", hint="确认视频包含有效时长信息")
    duration_f = float(duration)
    warnings: list[str] = []

    if args.at is not None:
        times = _parse_at_times(args.at, duration_f)
        query_range = [min(times), max(times)]
        audio_start = min(times)
        audio_end = min(duration_f, max(times) + 0.5)
    else:
        start, end = parse_range(args.range)
        if start < 0 or end > duration_f + 0.001:
            raise SegError(
                "INPUT_RANGE",
                f"采样区间超出视频时长：{args.range}",
                hint=f"确保 0 <= start < end <= {duration_f:.3f}",
                details={"start": start, "end": end, "duration": duration_f},
            )
        end = min(end, duration_f)
        if start >= end:
            raise SegError("INPUT_RANGE", "采样区间为空", details={"start": start, "end": end})
        query_range = [round_time(start), round_time(end)]
        times = _range_times(start, end)
        audio_start, audio_end = start, end

    fps = float(probe.get("fps") or 25.0)
    if fps <= 0:
        fps = 25.0
    max_volume, silent_intervals = _audio_analysis(source, bool(probe["has_audio"]), audio_start, audio_end)
    points: list[dict[str, Any]] = []
    for t in times:
        current_img = extract_frame_image(source, t)
        prev_t = max(0.0, t - 1.0 / fps)
        prev_img = extract_frame_image(source, prev_t) if prev_t < t - 1e-6 else current_img
        cur_gray = image_to_gray(current_img)
        prev_gray = image_to_gray(prev_img)
        metrics = frame_metrics(current_img)
        diff = frame_diff(prev_gray, cur_gray)
        motion_kind = classify_motion(prev_gray, cur_gray, diff)
        if probe["has_audio"]:
            peak_db: float | None = max_volume
            silent: bool | None = any(start <= t <= end for start, end in silent_intervals)
        else:
            peak_db = None
            silent = None
        points.append(
            {
                "t": round_time(t),
                "luma": round_time(metrics["luma"]),
                "sharpness": round_time(metrics["sharpness"]),
                "contrast": round_time(metrics["contrast"]),
                "overexposed_ratio": round_score(metrics["overexposed_ratio"]),
                "underexposed_ratio": round_score(metrics["underexposed_ratio"]),
                "frame_diff": round_score(diff),
                "motion_kind": motion_kind,
                "audio_peak_db": peak_db,
                "silent": silent,
            }
        )

    result: dict[str, Any] = {
        "kind": "inspect",
        "version": 1,
        "source": str(source.resolve()),
        "range": query_range,
        "points": points,
        "warnings": warnings,
    }
    out_path: str | None = None
    if args.out:
        out = Path(args.out)
        ensure_output_absent(out, False)
        out_path = write_json(out, result, force=False)
    envelope = success_envelope(
        out=out_path,
        summary={"point_count": len(points), "range": query_range, "has_audio": probe["has_audio"]},
        warnings=warnings,
        data=None if out_path else result,
    )
    return envelope
