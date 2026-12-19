"""detect.cuts：硬切候选检测。"""

from __future__ import annotations

import argparse
from typing import Any

from ..contracts import round_score, round_time
from ..defaults import CUT_DIFF_THRESHOLD, CUT_HIST_THRESHOLD, CUT_MERGE_GAP_SECONDS
from .analysis import analyze_video
from .common import (
    add_detect_parser,
    build_evidence,
    build_media_meta,
    cfg_float,
    get_config,
    make_point,
    require_video,
    resolve_range,
    save_evidence,
)


def collect_cuts(
    metrics: list[dict[str, Any]],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    diff_threshold = cfg_float(config, "detect.hard_cut.diff", CUT_DIFF_THRESHOLD)
    hist_threshold = cfg_float(config, "detect.hard_cut.hist", CUT_HIST_THRESHOLD)
    merge_gap = cfg_float(config, "detect.hard_cut.merge_gap_seconds", CUT_MERGE_GAP_SECONDS)
    candidates: list[dict[str, Any]] = []
    for metric in metrics[1:]:
        diff = float(metric["diff"])
        hist = float(metric["hist"])
        if diff < diff_threshold or hist < hist_threshold:
            continue
        confidence = min(1.0, max(0.0, (diff - diff_threshold) / max(diff_threshold, 1e-6)))
        candidates.append(
            {
                "t": round_time(float(metric["t"])),
                "score": round_score(confidence),
                "data": {
                    "diff": round_score(diff),
                    "hist": round_score(hist),
                    "fingerprint": round_score(float(metric.get("fingerprint", 0.0))),
                },
            }
        )
    merged: list[dict[str, Any]] = []
    for candidate in candidates:
        if merged and candidate["t"] - merged[-1]["t"] < merge_gap - 1e-9:
            continue
        merged.append(candidate)
    items = [make_point("hard_cut", item["t"], item["score"], item["data"]) for item in merged]
    return items, []


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = add_detect_parser(subparsers, "cuts", "检测视频硬切点")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    meta = build_media_meta(args.source)
    require_video(meta)
    range_pair = resolve_range(meta, args.range_text)
    config = get_config(args)
    analysis = analyze_video(meta, range_pair, config, need_frames=True, need_motion=False)
    items, warnings = collect_cuts(analysis["metrics"], config)
    evidence = build_evidence(
        meta,
        range_pair,
        ["cuts"],
        items,
        warnings=[*analysis["warnings"], *warnings],
        config=config,
    )
    return save_evidence(args.out, evidence, force=bool(args.force))
