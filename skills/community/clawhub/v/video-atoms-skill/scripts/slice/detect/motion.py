"""detect.motion：逐样本运动序列与运动画像（不做稳定性判定）。"""

from __future__ import annotations

import argparse
from typing import Any

from ..contracts import round_time
from ..defaults import (
    STABILITY_FAST_PAN_PX_S,
    STABILITY_FAST_ZOOM_PCT_S,
    STABILITY_HANDHELD_RESIDUAL_MEDIAN,
)
from .analysis import analyze_video
from .common import (
    add_detect_parser,
    build_evidence,
    build_media_meta,
    cfg_float,
    get_config,
    require_video,
    resolve_range,
    save_evidence,
)


def _sample_kind(
    sample: dict[str, Any],
    fast_pan: float,
    fast_zoom: float,
    handheld_residual: float,
) -> tuple[str, float]:
    tx = float(sample["tx_px_s"])
    ty = float(sample["ty_px_s"])
    scale = float(sample["scale_pct_s"])
    rotation = float(sample["rot_deg_s"])
    residual = float(sample["residual_p90"])
    pan_norm = abs(tx) / max(fast_pan, 1e-6)
    tilt_norm = abs(ty) / max(fast_pan, 1e-6)
    zoom_norm = abs(scale) / max(fast_zoom, 1e-6)
    roll_norm = abs(rotation) / 10.0
    dominant = max(pan_norm, tilt_norm, zoom_norm, roll_norm)
    if dominant >= 0.5:
        if zoom_norm == dominant:
            return ("zoom_in" if scale > 0 else "zoom_out"), abs(scale)
        if pan_norm == dominant:
            return ("pan_right" if tx > 0 else "pan_left"), abs(tx)
        if tilt_norm == dominant:
            # 画面内容下移（ty>0）对应相机上仰，上移对应下俯
            return ("tilt_up" if ty > 0 else "tilt_down"), abs(ty)
        return ("roll_cw" if rotation > 0 else "roll_ccw"), abs(rotation)
    if residual >= max(handheld_residual, 0.06):
        return "mixed", residual
    if residual >= handheld_residual:
        return "handheld", residual
    return "static", 0.0


def build_motion_profile(
    samples: list[dict[str, Any]],
    range_pair: tuple[float, float],
    meta: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, Any]:
    if not samples:
        return {"segments": [], "events": []}
    range_start, range_end = range_pair
    fast_pan = cfg_float(config, "detect.stability.fast_pan_px_s", STABILITY_FAST_PAN_PX_S)
    fast_zoom = cfg_float(config, "detect.stability.fast_zoom_pct_s", STABILITY_FAST_ZOOM_PCT_S)
    handheld_residual = cfg_float(
        config, "detect.stability.handheld_residual_median", STABILITY_HANDHELD_RESIDUAL_MEDIAN
    )
    segments: list[dict[str, Any]] = []
    for sample in samples:
        kind, amplitude = _sample_kind(sample, fast_pan, fast_zoom, handheld_residual)
        start = max(range_start, round_time(float(sample["t"]) - float(sample["dt"])))
        end = min(range_end, round_time(float(sample["t"])))
        if end <= start:
            end = min(range_end, round_time(start + float(sample["dt"])))
        if segments and segments[-1]["kind"] == kind and abs(start - segments[-1]["end"]) <= 0.26:
            segments[-1]["end"] = round_time(max(float(segments[-1]["end"]), end))
            segments[-1]["amplitude"] = round(max(float(segments[-1]["amplitude"]), amplitude), 3)
        else:
            segments.append(
                {
                    "start": round_time(start),
                    "end": round_time(end),
                    "kind": kind,
                    "amplitude": round(amplitude, 3),
                }
            )
    events: list[dict[str, Any]] = []
    for segment in segments:
        if segment["kind"] == "static":
            continue
        amplitude = float(segment["amplitude"])
        if segment["kind"] in {"zoom_in", "zoom_out"}:
            ratio = amplitude / max(fast_zoom, 1e-6)
        elif segment["kind"] in {"pan_left", "pan_right", "tilt_up", "tilt_down"}:
            ratio = amplitude / max(fast_pan, 1e-6)
        elif segment["kind"] in {"roll_cw", "roll_ccw"}:
            ratio = amplitude / 10.0
        else:
            ratio = amplitude / max(handheld_residual, 1e-6)
        severity = "low" if ratio < 1.5 else ("medium" if ratio < 2.5 else "high")
        events.append({"t": round_time(float(segment["start"])), "kind": segment["kind"], "severity": severity})
    return {"segments": segments, "events": events}


def collect_motion(
    samples: list[dict[str, Any]],
    range_pair: tuple[float, float],
    meta: dict[str, Any],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any], list[str]]:
    profile = build_motion_profile(samples, range_pair, meta, config)
    series = {"motion_samples": samples}
    stats_extra = {"motion_profile": profile}
    return [], series, stats_extra, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "motion", "输出逐样本运动序列与运动画像")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=False, need_motion=True)
    items, series, stats_extra, warnings = collect_motion(analysis["motion_samples"], range_pair, meta, config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["motion"],
        items,
        series=series,
        stats_extra=stats_extra,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
