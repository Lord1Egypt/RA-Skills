"""detect.freeze：画面冻结区间检测（排除纯黑静止）。"""

from __future__ import annotations

import argparse
from typing import Any

from ..contracts import round_time
from ..defaults import FREEZE_MIN_SECONDS, FREEZE_NOISE
from .analysis import analyze_video
from .black import detect_black_runs
from .common import (
    add_detect_parser,
    build_evidence,
    build_media_meta,
    cfg_float,
    get_config,
    make_interval,
    require_video,
    resolve_range,
    save_evidence,
)


def _overlap(start: float, end: float, other_start: float, other_end: float) -> float:
    return max(0.0, min(end, other_end) - max(start, other_start))


def detect_freeze_runs(
    metrics: list[dict[str, Any]],
    fps: float,
    range_pair: tuple[float, float],
    config: dict[str, Any],
    black_runs: list[dict[str, float | int]] | None = None,
) -> list[tuple[float, float]]:
    if len(metrics) < 2:
        return []
    frame_duration = 1.0 / fps
    range_start, range_end = range_pair
    noise = cfg_float(config, "detect.freeze.noise", FREEZE_NOISE)
    min_seconds = cfg_float(config, "detect.freeze.min_seconds", FREEZE_MIN_SECONDS)
    if black_runs is None:
        black_runs = detect_black_runs(metrics, fps, range_pair, config)
    black_intervals = [(float(run["start"]), float(run["end"])) for run in black_runs]

    times = [float(metric["t"]) for metric in metrics]
    boundaries = [0]
    for index in range(1, len(metrics)):
        if float(metrics[index]["mad_gray"]) >= noise:
            boundaries.append(index)
    boundaries.append(len(metrics))

    runs: list[tuple[float, float]] = []
    for left, right in zip(boundaries[:-1], boundaries[1:], strict=True):
        start = max(range_start, times[left])
        if right < len(metrics):
            end = min(range_end, times[right])
        else:
            end = min(range_end, times[len(metrics) - 1] + frame_duration)
        duration = end - start
        if duration < min_seconds - 1e-6:
            continue
        covered = sum(_overlap(start, end, b_start, b_end) for b_start, b_end in black_intervals)
        if covered >= duration * 0.9:
            continue
        runs.append((round_time(start), round_time(end)))
    return runs


def collect_freeze(
    metrics: list[dict[str, Any]],
    fps: float,
    range_pair: tuple[float, float],
    config: dict[str, Any],
    black_runs: list[dict[str, float | int]] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    runs = detect_freeze_runs(metrics, fps, range_pair, config, black_runs=black_runs)
    items = [make_interval("freeze", start, end, score=None, data={}) for start, end in runs]
    return items, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "freeze", "检测画面冻结区间")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=True, need_motion=False)
    items, warnings = collect_freeze(analysis["metrics"], analysis["fps"], range_pair, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["freeze"],
        items,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
