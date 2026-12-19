"""detect.black：黑场区间检测。"""

from __future__ import annotations

import argparse
from typing import Any

import numpy as np

from ..defaults import BLACK_MIN_SECONDS, BLACK_PIC_TH, BLACK_PIX_TH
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


def detect_black_runs(
    metrics: list[dict[str, Any]],
    fps: float,
    range_pair: tuple[float, float],
    config: dict[str, Any],
) -> list[dict[str, float | int]]:
    if not metrics:
        return []
    min_seconds = cfg_float(config, "detect.black.min_seconds", BLACK_MIN_SECONDS)
    pic_th = cfg_float(config, "detect.black.pic_th", BLACK_PIC_TH)
    pix_th = cfg_float(config, "detect.black.pix_th", BLACK_PIX_TH)
    cutoff = int(max(0, min(255, round(pix_th * 255.0))))
    flags: list[bool] = []
    for metric in metrics:
        hist = np.asarray(metric["luma_hist"], dtype=np.float64)
        total = float(hist.sum())
        ratio = float(hist[: cutoff + 1].sum() / total) if total > 0 else 0.0
        flags.append(ratio >= pic_th)
    times = [float(metric["t"]) for metric in metrics]
    return runs_from_flags(times, flags, 1.0 / fps, min_seconds, range_pair[1])


def collect_black(
    metrics: list[dict[str, Any]],
    fps: float,
    range_pair: tuple[float, float],
    config: dict[str, Any],
    black_runs: list[dict[str, float | int]] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    runs = black_runs if black_runs is not None else detect_black_runs(metrics, fps, range_pair, config)
    items = [make_interval("black", float(run["start"]), float(run["end"]), score=None, data={}) for run in runs]
    return items, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "black", "检测黑场区间")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=True, need_motion=False)
    items, warnings = collect_black(analysis["metrics"], analysis["fps"], range_pair, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["black"],
        items,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
