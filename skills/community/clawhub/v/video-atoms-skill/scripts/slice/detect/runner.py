"""detect.run：单遍解码执行所选检测项并输出统一 evidence.json。"""

from __future__ import annotations

import argparse
from typing import Any

from ..defaults import PRODUCERS
from ..errors import SegError
from .analysis import analyze_video
from .audio import analyze_audio
from .black import collect_black, detect_black_runs
from .common import (
    add_detect_parser,
    build_evidence,
    build_media_meta,
    clean_warnings,
    get_config,
    require_video,
    resolve_range,
    save_evidence,
)
from .cuts import collect_cuts
from .freeze import collect_freeze
from .motion import collect_motion
from .quality import collect_quality
from .stability import collect_stability
from .transitions import collect_transitions


def _parse_name_list(text: str, flag: str, *, allow_keywords: bool) -> list[str]:
    raw = text.strip()
    if not raw:
        raise SegError("USAGE_INVALID", f"{flag} 不能为空", hint="传入逗号分隔的检测项，或 all/none")
    parts = [part.strip() for part in raw.split(",")]
    if any(not part for part in parts):
        raise SegError("USAGE_INVALID", f"{flag} 含空项：{text}", details={"value": text})
    if allow_keywords and len(parts) == 1 and parts[0] in {"all", "none"}:
        return parts
    if any(part in {"all", "none"} for part in parts):
        raise SegError(
            "USAGE_INVALID",
            f"{flag} 中 all/none 不能与其他项混用",
            hint="使用 all、none，或逗号分隔的检测项 id",
            details={"value": text},
        )
    unknown = [part for part in parts if part not in PRODUCERS]
    if unknown:
        raise SegError(
            "USAGE_INVALID",
            f"{flag} 包含未知检测项：{','.join(unknown)}",
            hint=f"可选检测项：{','.join(PRODUCERS)}",
            details={"unknown": unknown, "allowed": list(PRODUCERS)},
        )
    return parts


def resolve_checks(checks_text: str, skip_text: str | None) -> list[str]:
    checks_parts = _parse_name_list(checks_text, "--checks", allow_keywords=True)
    if checks_parts == ["all"]:
        selected = set(PRODUCERS)
    elif checks_parts == ["none"]:
        selected = set()
    else:
        selected = set(checks_parts)
    if skip_text is not None and skip_text.strip():
        skip_parts = _parse_name_list(skip_text, "--skip", allow_keywords=False)
        selected -= set(skip_parts)
    return [name for name in PRODUCERS if name in selected]


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "run", "单遍解码执行多项检测", allow_audio=True)
    parser.add_argument("--checks", default="all", help="执行项：all|none|逗号子集（默认 all）")
    parser.add_argument("--skip", default=None, help="从当前集合扣除的检测项，逗号分隔")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    selected = resolve_checks(str(args.checks), args.skip)
    selected_set = set(selected)
    meta = build_media_meta(args.source)
    if selected_set - {"audio"} or not selected_set:
        require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)

    items: list[dict[str, Any]] = []
    series: dict[str, Any] = {}
    stats_extra: dict[str, Any] = {}
    warnings: list[str] = []

    need_frames = bool(selected_set & {"cuts", "transitions", "quality", "black", "freeze"})
    need_motion = bool(selected_set & {"stability", "motion"})
    if need_frames or need_motion:
        analysis = analyze_video(meta, range_pair, config, need_frames=need_frames, need_motion=need_motion)
        warnings.extend(analysis["warnings"])
        metrics = analysis["metrics"]
        motion_samples = analysis["motion_samples"]
        fps = analysis["fps"]

        black_runs: list[dict[str, float | int]] | None = None
        if "black" in selected_set or "freeze" in selected_set:
            black_runs = detect_black_runs(metrics, fps, range_pair, config)
        if "cuts" in selected_set:
            sub_items, sub_warnings = collect_cuts(metrics, config)
            items.extend(sub_items)
            warnings.extend(sub_warnings)
        if "transitions" in selected_set:
            sub_items, sub_warnings = collect_transitions(metrics, fps, range_pair, config)
            items.extend(sub_items)
            warnings.extend(sub_warnings)
        if "quality" in selected_set:
            sub_items, sub_series, sub_warnings = collect_quality(metrics, fps, range_pair, config)
            items.extend(sub_items)
            series.update(sub_series)
            warnings.extend(sub_warnings)
        if "black" in selected_set:
            sub_items, sub_warnings = collect_black(metrics, fps, range_pair, config, black_runs=black_runs)
            items.extend(sub_items)
            warnings.extend(sub_warnings)
        if "freeze" in selected_set:
            sub_items, sub_warnings = collect_freeze(metrics, fps, range_pair, config, black_runs=black_runs)
            items.extend(sub_items)
            warnings.extend(sub_warnings)
        if "stability" in selected_set:
            sub_items, sub_warnings = collect_stability(motion_samples, range_pair, meta, config)
            items.extend(sub_items)
            warnings.extend(sub_warnings)
        if "motion" in selected_set:
            sub_items, sub_series, sub_stats_extra, sub_warnings = collect_motion(
                motion_samples, range_pair, meta, config
            )
            items.extend(sub_items)
            series.update(sub_series)
            stats_extra.update(sub_stats_extra)
            warnings.extend(sub_warnings)

    if "audio" in selected_set:
        audio_items, audio_stats, audio_warnings = analyze_audio(meta, range_pair, config)
        items.extend(audio_items)
        stats_extra.update(audio_stats)
        warnings.extend(audio_warnings)

    evidence = build_evidence(
        meta,
        range_pair,
        selected,
        items,
        series=series,
        stats_extra=stats_extra,
        warnings=clean_warnings(warnings),
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
