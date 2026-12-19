"""intervals.extract：从 evidence / transcript / intervals 提取区间列表。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..contracts import abs_path, load_json, round_time, success_envelope, write_json
from ..errors import SegError
from .common import (
    EPS,
    apply_filters,
    dedupe_warnings,
    is_number,
    load_evidence_for_intervals,
    load_intervals_file,
    make_interval,
    parse_filters,
    sort_intervals,
    validate_source_value,
)


def _transcript_intervals(payload: Any, path_value: str) -> tuple[dict[str, Any], int]:
    if not isinstance(payload, dict) or payload.get("kind") != "transcript" or payload.get("version") != 1:
        raise SegError(
            "INPUT_INVALID",
            f"不是合法的 transcript.json：{Path(path_value).name}",
            hint="传入 kind=transcript、version=1 的产物，或 evidence/intervals JSON",
            details={"path": abs_path(path_value)},
        )
    source = validate_source_value(payload.get("source"), path_value)
    duration = payload.get("duration")
    range_value: list[float] | None = None
    if duration is not None:
        if not is_number(duration) or float(duration) < 0:
            raise SegError(
                "INPUT_INVALID",
                "transcript.json 的 duration 必须为非负数字或 null",
                details={"path": abs_path(path_value), "duration": duration},
            )
        if float(duration) > EPS:
            range_value = [0.0, round_time(float(duration))]
    sentences = payload.get("sentences")
    if not isinstance(sentences, list):
        raise SegError(
            "INPUT_INVALID",
            "transcript.json 缺少 sentences 数组",
            details={"path": abs_path(path_value)},
        )
    intervals: list[dict[str, Any]] = []
    for index, sentence in enumerate(sentences):
        if not isinstance(sentence, dict):
            raise SegError(
                "INPUT_INVALID",
                f"transcript.json 的 sentences[{index}] 不是对象",
                details={"path": abs_path(path_value), "index": index},
            )
        start = sentence.get("start")
        end = sentence.get("end")
        if not is_number(start) or not is_number(end) or float(end) <= float(start) + EPS:
            raise SegError(
                "INPUT_INVALID",
                f"transcript.json 的 sentences[{index}] 时间无效",
                hint="确认句子满足 0 <= start < end",
                details={"path": abs_path(path_value), "index": index, "start": start, "end": end},
            )
        intervals.append(make_interval(float(start), float(end), "sentence"))
    warnings_raw = payload.get("warnings", [])
    warnings = [str(w) for w in warnings_raw] if isinstance(warnings_raw, list) else []
    return {
        "source": source,
        "range": range_value,
        "intervals": sort_intervals(intervals),
        "warnings": warnings,
    }, 0


def _load_source(path_value: str) -> tuple[dict[str, Any], int]:
    payload = load_json(path_value)
    kind = payload.get("kind") if isinstance(payload, dict) else None
    if kind == "evidence":
        loaded = load_evidence_for_intervals(path_value)
        return loaded, len(loaded["points"])
    if kind == "transcript":
        return _transcript_intervals(payload, path_value)
    if kind == "intervals":
        loaded = load_intervals_file(path_value)
        return loaded, 0
    raise SegError(
        "INPUT_INVALID",
        f"intervals.extract 只接受 evidence / transcript / intervals：{Path(path_value).name}",
        hint="传入由 detect、media.subtitle-parse 或 intervals.* 生成的 JSON",
        details={"path": abs_path(path_value), "kind": kind},
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("extract", help="从 evidence / transcript / intervals 提取区间列表")
    parser.add_argument("source", help="evidence.json / transcript.json / intervals.json 路径")
    parser.add_argument("--out", required=True, help="输出 intervals.json 路径")
    parser.add_argument("--label", default=None, help="按标签过滤，逗号分隔")
    parser.add_argument("--min-score", default=None, help="最小 score（0–1）")
    parser.add_argument("--min-duration", default=None, help="最小区间时长（秒）")
    parser.add_argument("--max-duration", default=None, help="最大区间时长（秒）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    loaded, skipped_points = _load_source(args.source)
    filters = parse_filters(args)
    intervals = sort_intervals(apply_filters(list(loaded["intervals"]), filters))
    warnings = list(loaded.get("warnings", []))
    if skipped_points:
        warnings.append(f"跳过 {skipped_points} 个 point 事件（intervals 只包含 start < end 的区间）")
    output_warnings = dedupe_warnings(warnings)
    payload: dict[str, Any] = {
        "kind": "intervals",
        "version": 1,
        "source": loaded.get("source"),
        "range": loaded.get("range"),
        "intervals": intervals,
        "warnings": output_warnings,
    }
    out = write_json(args.out, payload, force=bool(args.force))
    summary = {
        "interval_count": len(intervals),
        "skipped_points": skipped_points,
    }
    return success_envelope(out=out, summary=summary, warnings=output_warnings)
