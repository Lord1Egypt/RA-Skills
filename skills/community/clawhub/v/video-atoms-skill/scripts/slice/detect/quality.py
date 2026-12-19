"""detect.quality：画质异常与白帧检测。"""

from __future__ import annotations

import argparse
import math
from statistics import median
from typing import Any

from ..contracts import round_score, round_time
from ..defaults import (
    QUALITY_BAD_EXPOSURE_PIXEL_RATIO,
    QUALITY_BUCKET_SECONDS,
    QUALITY_HIGH_BRIGHTNESS,
    QUALITY_LOW_BRIGHTNESS,
    QUALITY_LOW_CONTRAST_STD,
    QUALITY_LOW_SHARPNESS_STD_MIN,
    QUALITY_LOW_SHARPNESS_VAR,
    QUALITY_WHITE_LUMA,
    QUALITY_WHITE_MIN_SECONDS,
    QUALITY_WHITE_QUANTILE_DIFF,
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


def _merge_buckets(entries: list[tuple[float, float, float]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for start, end, value in entries:
        if merged and abs(start - merged[-1]["end"]) <= 1e-6:
            merged[-1]["end"] = end
            merged[-1]["values"].append(value)
        else:
            merged.append({"start": start, "end": end, "values": [value]})
    return merged


def _quality_thresholds(config: dict[str, Any]) -> dict[str, float]:
    return {
        "bucket_seconds": max(0.01, cfg_float(config, "detect.quality.bucket_seconds", QUALITY_BUCKET_SECONDS)),
        "low_sharpness_var": cfg_float(config, "detect.quality.low_sharpness_var", QUALITY_LOW_SHARPNESS_VAR),
        "low_sharpness_std_min": cfg_float(
            config, "detect.quality.low_sharpness_std_min", QUALITY_LOW_SHARPNESS_STD_MIN
        ),
        "low_brightness": cfg_float(config, "detect.quality.low_brightness", QUALITY_LOW_BRIGHTNESS),
        "high_brightness": cfg_float(config, "detect.quality.high_brightness", QUALITY_HIGH_BRIGHTNESS),
        "low_contrast_std": cfg_float(config, "detect.quality.low_contrast_std", QUALITY_LOW_CONTRAST_STD),
        "bad_exposure_pixel_ratio": cfg_float(
            config, "detect.quality.bad_exposure_pixel_ratio", QUALITY_BAD_EXPOSURE_PIXEL_RATIO
        ),
        "white_luma": cfg_float(config, "detect.quality.white_luma", QUALITY_WHITE_LUMA),
        "white_quantile_diff": cfg_float(config, "detect.quality.white_quantile_diff", QUALITY_WHITE_QUANTILE_DIFF),
        "white_min_seconds": cfg_float(config, "detect.quality.white_min_seconds", QUALITY_WHITE_MIN_SECONDS),
    }


def _bucket_summary(frames: list[dict[str, Any]]) -> tuple[float, float, float, float, float]:
    sharp_med = float(median([float(frame["sharpness"]) for frame in frames]))
    contrast_med = float(median([float(frame["contrast"]) for frame in frames]))
    luma_mean = sum(float(frame["luma"]) for frame in frames) / len(frames)
    over_mean = sum(float(frame["over_ratio"]) for frame in frames) / len(frames)
    under_mean = sum(float(frame["under_ratio"]) for frame in frames) / len(frames)
    return sharp_med, contrast_med, luma_mean, over_mean, under_mean


def _classify_bucket(
    summary: tuple[float, float, float, float, float],
    thresholds: dict[str, float],
) -> dict[str, float]:
    sharp_med, contrast_med, luma_mean, over_mean, under_mean = summary
    worst_exposure_ratio = max(over_mean, under_mean)
    hits: dict[str, float] = {}
    if sharp_med < thresholds["low_sharpness_var"] and contrast_med >= thresholds["low_sharpness_std_min"]:
        hits["low_sharpness"] = sharp_med
    if contrast_med < thresholds["low_contrast_std"]:
        hits["low_contrast"] = contrast_med
    if luma_mean > thresholds["high_brightness"]:
        hits["overexposed"] = luma_mean
    if luma_mean < thresholds["low_brightness"]:
        hits["underexposed"] = luma_mean
    if worst_exposure_ratio >= thresholds["bad_exposure_pixel_ratio"]:
        hits["bad_exposure"] = worst_exposure_ratio
    return hits


def collect_quality(
    metrics: list[dict[str, Any]],
    fps: float,
    range_pair: tuple[float, float],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    if not metrics:
        return [], {"quality_samples": []}, []
    frame_duration = 1.0 / fps
    range_start, range_end = range_pair
    thresholds = _quality_thresholds(config)
    bucket_seconds = thresholds["bucket_seconds"]

    buckets: dict[int, list[dict[str, Any]]] = {}
    for metric in metrics:
        index = int(math.floor(float(metric["t"]) / bucket_seconds + 1e-9))
        buckets.setdefault(index, []).append(metric)

    flagged: dict[str, list[tuple[float, float, float]]] = {
        "low_sharpness": [],
        "bad_exposure": [],
        "low_contrast": [],
        "overexposed": [],
        "underexposed": [],
    }
    thresholds_report = {
        "low_sharpness": round(thresholds["low_sharpness_var"], 4),
        "bad_exposure": round(thresholds["bad_exposure_pixel_ratio"], 4),
        "low_contrast": round(thresholds["low_contrast_std"], 4),
        "overexposed": round(thresholds["high_brightness"], 4),
        "underexposed": round(thresholds["low_brightness"], 4),
    }
    samples: list[dict[str, Any]] = []
    for index in sorted(buckets):
        frames = buckets[index]
        start = max(range_start, round_time(index * bucket_seconds))
        end = min(range_end, round_time((index + 1) * bucket_seconds))
        if end <= start:
            continue
        summary = _bucket_summary(frames)
        sharp_med, contrast_med, luma_mean, over_mean, under_mean = summary
        samples.append(
            {
                "t": round_time(start),
                "sharpness": round(sharp_med, 3),
                "exposure": round(luma_mean, 3),
                "raw": {
                    "contrast": round(contrast_med, 3),
                    "overexposed_ratio": round_score(over_mean),
                    "underexposed_ratio": round_score(under_mean),
                },
            }
        )
        for label, value in _classify_bucket(summary, thresholds).items():
            flagged[label].append((start, end, value))

    items: list[dict[str, Any]] = []
    for label, entries in flagged.items():
        for segment in _merge_buckets(entries):
            segment_start = float(segment["start"])
            segment_end = float(segment["end"])
            values = list(segment["values"])
            avg_value = sum(values) / len(values)
            items.append(
                make_interval(
                    label,
                    segment_start,
                    segment_end,
                    score=None,
                    data={"value": round(avg_value, 4), "threshold": thresholds_report[label]},
                )
            )

    white_flags = [
        float(metric["luma"]) >= thresholds["white_luma"]
        and (float(metric["q98"]) - float(metric["q02"])) <= thresholds["white_quantile_diff"]
        for metric in metrics
    ]
    times = [float(metric["t"]) for metric in metrics]
    for run in runs_from_flags(times, white_flags, frame_duration, thresholds["white_min_seconds"], range_end):
        items.append(make_interval("white", float(run["start"]), float(run["end"]), score=None, data={}))

    return items, {"quality_samples": samples}, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "quality", "检测画质异常与白帧")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=True, need_motion=False)
    items, series, warnings = collect_quality(analysis["metrics"], analysis["fps"], range_pair, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["quality"],
        items,
        series=series,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
