"""detect.transitions：转场/渐变区间检测。"""

from __future__ import annotations

import argparse
from typing import Any

from ..defaults import (
    DISSOLVE_DIFF_MAX,
    DISSOLVE_DIFF_MIN,
    DISSOLVE_HIST_MAX,
    DISSOLVE_HIST_MIN,
    DISSOLVE_MIN_SECONDS,
    TRANSITION_FADE_EDGE_SECONDS,
    TRANSITION_FADE_LUMA_HIGH,
    TRANSITION_FADE_LUMA_LOW,
    TRANSITION_FADE_MID_SECONDS,
    TRANSITION_WHITE_QUANTILE_DIFF,
)
from .analysis import analyze_video
from .common import (
    add_detect_parser,
    build_evidence,
    build_media_meta,
    cfg_float,
    get_config,
    make_interval,
    require_video,
    resolve_range,
    runs_from_flags,
    save_evidence,
)


def _flagged_runs(flags: list[bool]) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for index, flag in enumerate(flags):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            runs.append((start, index - 1))
            start = None
    if start is not None:
        runs.append((start, len(flags) - 1))
    return runs


def collect_transitions(
    metrics: list[dict[str, Any]],
    fps: float,
    range_pair: tuple[float, float],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    if not metrics:
        return [], []
    frame_duration = 1.0 / fps
    range_start, range_end = range_pair
    times = [float(metric["t"]) for metric in metrics]
    fade_low = cfg_float(config, "detect.transitions.fade_luma_low", TRANSITION_FADE_LUMA_LOW)
    fade_high = cfg_float(config, "detect.transitions.fade_luma_high", TRANSITION_FADE_LUMA_HIGH)
    quantile_diff = cfg_float(config, "detect.transitions.white_quantile_diff", TRANSITION_WHITE_QUANTILE_DIFF)
    edge_seconds = cfg_float(config, "detect.transitions.fade_edge_seconds", TRANSITION_FADE_EDGE_SECONDS)
    mid_seconds = cfg_float(config, "detect.transitions.fade_mid_seconds", TRANSITION_FADE_MID_SECONDS)
    dissolve_diff_min = cfg_float(config, "detect.transitions.dissolve_diff_min", DISSOLVE_DIFF_MIN)
    dissolve_diff_max = cfg_float(config, "detect.transitions.dissolve_diff_max", DISSOLVE_DIFF_MAX)
    dissolve_hist_min = cfg_float(config, "detect.transitions.dissolve_hist_min", DISSOLVE_HIST_MIN)
    dissolve_hist_max = cfg_float(config, "detect.transitions.dissolve_hist_max", DISSOLVE_HIST_MAX)
    dissolve_min = cfg_float(config, "detect.transitions.dissolve_min_seconds", DISSOLVE_MIN_SECONDS)

    items: list[dict[str, Any]] = []
    black_flags = [float(metric["luma"]) <= fade_low for metric in metrics]
    for run in runs_from_flags(times, black_flags, frame_duration, 0.0, range_end):
        start = float(run["start"])
        end = float(run["end"])
        duration = end - start
        if start <= range_start + 1e-6 and end >= range_end - 1e-6:
            label = "fade_to_black"
            minimum = mid_seconds
        elif start <= range_start + 1e-6:
            label = "fade_in"
            minimum = edge_seconds
        elif end >= range_end - 1e-6:
            label = "fade_out"
            minimum = edge_seconds
        else:
            label = "fade_to_black"
            minimum = mid_seconds
        if duration >= minimum - 1e-6:
            items.append(make_interval(label, start, end, score=1.0))

    white_flags = [
        float(metric["luma"]) >= fade_high and (float(metric["q98"]) - float(metric["q02"])) <= quantile_diff
        for metric in metrics
    ]
    for run in runs_from_flags(times, white_flags, frame_duration, mid_seconds, range_end):
        items.append(make_interval("fade_to_white", float(run["start"]), float(run["end"]), score=1.0))

    dissolve_flags = [dissolve_diff_min <= float(metric["diff"]) <= dissolve_diff_max for metric in metrics]
    for start_index, end_index in _flagged_runs(dissolve_flags):
        start = times[start_index]
        end = min(range_end, times[end_index] + frame_duration)
        if end - start < dissolve_min - 1e-6:
            continue
        window = metrics[start_index : end_index + 1]
        mean_hist = sum(float(metric["hist"]) for metric in window) / max(len(window), 1)
        if not (dissolve_hist_min <= mean_hist <= dissolve_hist_max):
            continue
        items.append(make_interval("dissolve", start, end, score=1.0))
    return items, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "transitions", "检测转场与渐变区间")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=True, need_motion=False)
    items, warnings = collect_transitions(analysis["metrics"], analysis["fps"], range_pair, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["transitions"],
        items,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
