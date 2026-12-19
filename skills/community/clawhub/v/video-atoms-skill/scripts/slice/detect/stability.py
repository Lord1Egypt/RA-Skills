"""detect.stability：基于光流样本的稳定性异常检测。"""

from __future__ import annotations

import argparse
import math
from typing import Any

import numpy as np

from ..contracts import round_score, round_time
from ..defaults import (
    STABILITY_FAST_PAN_PX_S,
    STABILITY_FAST_ZOOM_PCT_S,
    STABILITY_HANDHELD_ENTROPY_MIN,
    STABILITY_HANDHELD_RESIDUAL_MEDIAN,
    STABILITY_HOP_SECONDS,
    STABILITY_JITTER_ACCEL_RATIO,
    STABILITY_JITTER_RESIDUAL_MIN,
    STABILITY_MERGE_GAP_SECONDS,
    STABILITY_MIN_SECONDS,
    STABILITY_SUSTAIN_SECONDS,
    STABILITY_VJERK_AMP_H_RATIO,
    STABILITY_VJERK_ZERO_CROSS_MIN,
    STABILITY_WINDOW_SECONDS,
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
    save_evidence,
)


def _stability_params(config: dict[str, Any]) -> dict[str, float]:
    return {
        "window_seconds": max(0.05, cfg_float(config, "detect.stability.window_seconds", STABILITY_WINDOW_SECONDS)),
        "hop_seconds": max(0.01, cfg_float(config, "detect.stability.hop_seconds", STABILITY_HOP_SECONDS)),
        "jitter_residual_min": cfg_float(config, "detect.stability.jitter_residual_min", STABILITY_JITTER_RESIDUAL_MIN),
        "jitter_accel_ratio": cfg_float(config, "detect.stability.jitter_accel_ratio", STABILITY_JITTER_ACCEL_RATIO),
        "fast_pan_px_s": cfg_float(config, "detect.stability.fast_pan_px_s", STABILITY_FAST_PAN_PX_S),
        "fast_zoom_pct_s": cfg_float(config, "detect.stability.fast_zoom_pct_s", STABILITY_FAST_ZOOM_PCT_S),
        "sustain_seconds": cfg_float(config, "detect.stability.sustain_seconds", STABILITY_SUSTAIN_SECONDS),
        "vjerk_zero_cross_min": cfg_float(
            config, "detect.stability.vjerk_zero_cross_min", STABILITY_VJERK_ZERO_CROSS_MIN
        ),
        "vjerk_amp_h_ratio": cfg_float(config, "detect.stability.vjerk_amp_h_ratio", STABILITY_VJERK_AMP_H_RATIO),
        "handheld_residual_median": cfg_float(
            config, "detect.stability.handheld_residual_median", STABILITY_HANDHELD_RESIDUAL_MEDIAN
        ),
        "handheld_entropy_min": cfg_float(
            config, "detect.stability.handheld_entropy_min", STABILITY_HANDHELD_ENTROPY_MIN
        ),
        "merge_gap_seconds": cfg_float(config, "detect.stability.merge_gap_seconds", STABILITY_MERGE_GAP_SECONDS),
    }


def _sample_accels(samples: list[dict[str, Any]]) -> list[float | None]:
    accels: list[float | None] = []
    for index in range(len(samples)):
        if index < 2:
            accels.append(None)
            continue
        prev2 = samples[index - 2]
        prev1 = samples[index - 1]
        cur = samples[index]
        d2_tx = float(cur["tx_px_s"]) - 2.0 * float(prev1["tx_px_s"]) + float(prev2["tx_px_s"])
        d2_ty = float(cur["ty_px_s"]) - 2.0 * float(prev1["ty_px_s"]) + float(prev2["ty_px_s"])
        d2_scale = float(cur["scale_pct_s"]) - 2.0 * float(prev1["scale_pct_s"]) + float(prev2["scale_pct_s"])
        d2_rot = float(cur["rot_deg_s"]) - 2.0 * float(prev1["rot_deg_s"]) + float(prev2["rot_deg_s"])
        accels.append(math.sqrt(d2_tx**2 + d2_ty**2 + d2_scale**2 + d2_rot**2))
    return accels


def _direction_entropy(samples: list[dict[str, Any]]) -> float:
    bins = [0] * 8
    count = 0
    for sample in samples:
        tx = float(sample["tx_px_s"])
        ty = float(sample["ty_px_s"])
        if abs(tx) < 1e-9 and abs(ty) < 1e-9:
            continue
        angle = math.atan2(ty, tx)
        if angle < 0:
            angle += 2.0 * math.pi
        sector = int(angle / (2.0 * math.pi) * 8.0) % 8
        bins[sector] += 1
        count += 1
    if count == 0:
        return 0.0
    entropy = 0.0
    for value in bins:
        if value == 0:
            continue
        probability = value / count
        entropy -= probability * math.log(probability)
    return max(0.0, min(1.0, entropy / math.log(8.0)))


def _zero_crossings(values: list[float]) -> int:
    crossings = 0
    previous_sign = 0
    for value in values:
        sign = 1 if value > 0 else (-1 if value < 0 else 0)
        if sign == 0:
            continue
        if previous_sign != 0 and sign != previous_sign:
            crossings += 1
        previous_sign = sign
    return crossings


def _confidence(ratio: float) -> float:
    return round_score(min(1.0, max(0.0, ratio / 2.0)))


def _severity(ratio: float) -> str:
    if ratio < 1.5:
        return "low"
    if ratio < 2.5:
        return "medium"
    return "high"


def _window_hf_ratio(
    in_window: list[tuple[int, dict[str, Any]]],
    accels: list[float | None],
    global_median_accel: float,
    eps: float,
) -> float:
    window_accels: list[float] = []
    for index, _sample in in_window:
        value = accels[index]
        if value is not None:
            window_accels.append(float(value))
    if not window_accels:
        return 0.0
    accel_p90 = float(np.percentile(window_accels, 90))
    if global_median_accel > eps:
        return accel_p90 / global_median_accel
    return 1e6 if accel_p90 > eps else 0.0


def _window_candidates(
    window_start: float,
    window_end: float,
    window_samples: list[dict[str, Any]],
    in_window: list[tuple[int, dict[str, Any]]],
    accels: list[float | None],
    global_median_accel: float,
    params: dict[str, float],
    display_height: float,
) -> list[tuple[str, dict[str, Any]]]:
    eps = 1e-6
    results: list[tuple[str, dict[str, Any]]] = []
    residuals = [float(sample["residual_p90"]) for sample in window_samples]
    residual_p90 = float(np.percentile(residuals, 90))
    residual_median = float(np.median(residuals))
    hf_ratio = _window_hf_ratio(in_window, accels, global_median_accel, eps)

    if residual_p90 >= params["jitter_residual_min"] and hf_ratio >= params["jitter_accel_ratio"]:
        results.append(
            (
                "jitter",
                {
                    "start": round_time(window_start),
                    "end": round_time(window_end),
                    "ratio": residual_p90 / max(params["jitter_residual_min"], eps),
                    "peak": residual_p90,
                    "detail": f"residual_p90 {residual_p90:.3f}, hf_ratio {hf_ratio:.2f}",
                },
            )
        )
    if window_end - window_start >= params["sustain_seconds"] - 1e-6:
        pan_speed = sum(float(sample["tx_px_s"]) for sample in window_samples) / len(window_samples)
        if abs(pan_speed) >= params["fast_pan_px_s"]:
            results.append(
                (
                    "fast_pan",
                    {
                        "start": round_time(window_start),
                        "end": round_time(window_end),
                        "ratio": abs(pan_speed) / max(params["fast_pan_px_s"], eps),
                        "peak": abs(pan_speed),
                        "detail": f"pan {pan_speed:.1f} px/s",
                    },
                )
            )
        zoom_speed = float(np.percentile([abs(float(sample["scale_pct_s"])) for sample in window_samples], 90))
        if zoom_speed >= params["fast_zoom_pct_s"]:
            results.append(
                (
                    "fast_zoom",
                    {
                        "start": round_time(window_start),
                        "end": round_time(window_end),
                        "ratio": zoom_speed / max(params["fast_zoom_pct_s"], eps),
                        "peak": zoom_speed,
                        "detail": f"zoom {zoom_speed:.1f} %/s",
                    },
                )
            )

    ty_values = [float(sample["ty_px_s"]) for sample in window_samples]
    ty_displacements = [float(sample["ty_px_s"]) * float(sample["dt"]) for sample in window_samples]
    crossings = _zero_crossings(ty_values)
    span = max(
        float(window_samples[-1]["t"]) - float(window_samples[0]["t"]) + float(window_samples[-1]["dt"]),
        1e-6,
    )
    zero_cross_rate = crossings / span
    ty_amplitude = max(ty_displacements) - min(ty_displacements) if ty_displacements else 0.0
    amp_threshold = params["vjerk_amp_h_ratio"] * display_height
    if zero_cross_rate >= params["vjerk_zero_cross_min"] and ty_amplitude >= amp_threshold:
        ratio = max(
            zero_cross_rate / max(params["vjerk_zero_cross_min"], eps),
            ty_amplitude / max(amp_threshold, eps),
        )
        results.append(
            (
                "vertical_jitter",
                {
                    "start": round_time(window_start),
                    "end": round_time(window_end),
                    "ratio": ratio,
                    "peak": ty_amplitude,
                    "detail": f"ty crossings {zero_cross_rate:.2f}/s, p2p {ty_amplitude:.2f}px",
                },
            )
        )

    entropy = _direction_entropy(window_samples)
    if residual_median >= params["handheld_residual_median"] and entropy >= params["handheld_entropy_min"]:
        results.append(
            (
                "handheld",
                {
                    "start": round_time(window_start),
                    "end": round_time(window_end),
                    "ratio": residual_median / max(params["handheld_residual_median"], eps),
                    "peak": residual_median,
                    "detail": f"median residual {residual_median:.3f}, entropy {entropy:.2f}",
                },
            )
        )
    return results


def _merge_candidates(
    candidates: list[dict[str, Any]],
    merge_gap: float,
    min_seconds: float,
) -> list[dict[str, Any]]:
    if not candidates:
        return []
    candidates.sort(key=lambda item: (item["start"], item["end"]))
    merged: list[dict[str, Any]] = []
    for candidate in candidates:
        if merged and candidate["start"] <= merged[-1]["end"] + merge_gap + 1e-9:
            current = merged[-1]
            current["end"] = round_time(max(float(current["end"]), float(candidate["end"])))
            if float(candidate["ratio"]) > float(current["ratio"]):
                current["ratio"] = candidate["ratio"]
                current["peak"] = candidate["peak"]
                current["detail"] = candidate["detail"]
        else:
            merged.append(dict(candidate))
    return [item for item in merged if float(item["end"]) - float(item["start"]) >= min_seconds - 1e-6]


def _window_starts(range_start: float, range_end: float, hop_seconds: float) -> list[float]:
    starts: list[float] = []
    cursor = range_start
    while cursor < range_end - 1e-6:
        starts.append(cursor)
        cursor += hop_seconds
    return starts or [range_start]


def collect_stability(
    samples: list[dict[str, Any]],
    range_pair: tuple[float, float],
    meta: dict[str, Any],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    if not samples:
        return [], []
    range_start, range_end = range_pair
    params = _stability_params(config)
    display_height = float(meta.get("display_height") or meta.get("height") or 1080)

    accels = _sample_accels(samples)
    numeric_accels = [value for value in accels if value is not None]
    global_median_accel = float(np.median(numeric_accels)) if numeric_accels else 0.0

    candidates: dict[str, list[dict[str, Any]]] = {
        "jitter": [],
        "fast_pan": [],
        "fast_zoom": [],
        "vertical_jitter": [],
        "handheld": [],
    }
    indexed_samples = list(enumerate(samples))
    for window_start in _window_starts(range_start, range_end, params["hop_seconds"]):
        window_end = min(range_end, window_start + params["window_seconds"])
        in_window = [
            (index, sample)
            for index, sample in indexed_samples
            if window_start - 1e-9 <= float(sample["t"]) <= window_end + 1e-9
        ]
        if not in_window:
            continue
        window_samples = [sample for _index, sample in in_window]
        for kind, candidate in _window_candidates(
            window_start,
            window_end,
            window_samples,
            in_window,
            accels,
            global_median_accel,
            params,
            display_height,
        ):
            candidates[kind].append(candidate)

    items: list[dict[str, Any]] = []
    for kind, kind_candidates in candidates.items():
        for item in _merge_candidates(kind_candidates, params["merge_gap_seconds"], STABILITY_MIN_SECONDS):
            ratio = float(item["ratio"])
            items.append(
                make_interval(
                    "unstable",
                    float(item["start"]),
                    float(item["end"]),
                    score=_confidence(ratio),
                    severity=_severity(ratio),
                    data={
                        "kind": kind,
                        "peak": round(float(item["peak"]), 4),
                        "detail": str(item["detail"]),
                    },
                )
            )
    return items, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "stability", "检测抖动/快速运动/手持等不稳定区间")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=False, need_motion=True)
    items, warnings = collect_stability(analysis["motion_samples"], range_pair, meta, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["stability"],
        items,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
