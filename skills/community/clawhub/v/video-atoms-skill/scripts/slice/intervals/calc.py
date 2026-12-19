"""intervals.calc：通用区间代数（并/交/差/补集/间隔/合并/过滤/外扩/吸附）。"""

from __future__ import annotations

import argparse
from typing import Any

from ..contracts import parse_range, round_time, success_envelope, write_json
from ..errors import SegError
from .common import (
    EPS,
    apply_filters,
    check_sources_match,
    clip_intervals,
    dedupe_warnings,
    finalize_intervals,
    intersect_ranges,
    load_intervals_file,
    load_with_file,
    make_interval,
    merge_intervals,
    parse_float_option,
    parse_label_set,
    split_and_merge_overlaps,
)

_OPS = (
    "union",
    "intersect",
    "subtract",
    "complement",
    "gaps",
    "merge",
    "filter",
    "pad",
    "snap",
)
_WITH_REQUIRED = {"intersect", "subtract", "snap"}


def _parse_nonneg(value: str | None, name: str) -> float | None:
    parsed = parse_float_option(value, name)
    if parsed is not None and parsed < 0:
        raise SegError("USAGE_INVALID", f"{name} 不能为负数", details={"value": parsed})
    return parsed


def _parse_params(args: argparse.Namespace) -> dict[str, Any]:
    op = args.op
    filter_labels: set[str] | None = None
    output_label: str | None = None
    if op == "filter":
        filter_labels = parse_label_set(args.label)
    elif args.label is not None:
        output_label = args.label.strip()
        if not output_label:
            raise SegError("USAGE_INVALID", "--label 不能为空", details={"op": op})
    min_score = _parse_nonneg(args.min_score, "--min-score")
    if min_score is not None and min_score > 1.0:
        raise SegError("USAGE_INVALID", "--min-score 必须在 [0, 1] 内", details={"value": min_score})
    min_duration = _parse_nonneg(args.min_duration, "--min-duration")
    max_duration = _parse_nonneg(args.max_duration, "--max-duration")
    if min_duration is not None and max_duration is not None and min_duration > max_duration + EPS:
        raise SegError(
            "USAGE_INVALID",
            "--min-duration 不能大于 --max-duration",
            details={"min_duration": min_duration, "max_duration": max_duration},
        )
    max_gap = _parse_nonneg(args.max_gap, "--max-gap")
    pad_before = _parse_nonneg(args.pad_before, "--pad-before")
    pad_after = _parse_nonneg(args.pad_after, "--pad-after")
    tolerance = _parse_nonneg(args.tolerance, "--tolerance")
    explicit_range = parse_range(args.range_text) if args.range_text is not None else None
    return {
        "op": op,
        "filter_labels": filter_labels,
        "output_label": output_label,
        "min_score": min_score,
        "min_duration": min_duration,
        "max_duration": max_duration,
        "max_gap": max_gap if max_gap is not None else 0.0,
        "pad_before": pad_before if pad_before is not None else 0.0,
        "pad_after": pad_after if pad_after is not None else 0.0,
        "tolerance": tolerance if tolerance is not None else 0.3,
        "explicit_range": explicit_range,
    }


def _subtract_span(
    start: float,
    end: float,
    blockers: list[dict[str, Any]],
) -> list[tuple[float, float]]:
    pieces: list[tuple[float, float]] = []
    cursor = start
    for blocker in blockers:
        b_start = float(blocker["start"])
        b_end = float(blocker["end"])
        if b_end <= cursor + EPS:
            continue
        if b_start >= end - EPS:
            break
        if b_start > cursor + EPS:
            pieces.append((cursor, min(b_start, end)))
        cursor = max(cursor, b_end)
        if cursor >= end - EPS:
            break
    if cursor < end - EPS:
        pieces.append((cursor, end))
    return pieces


def _op_union(
    base: list[dict[str, Any]], with_data: dict[str, Any] | None, params: dict[str, Any]
) -> list[dict[str, Any]]:
    pool = list(base)
    if with_data is not None:
        pool.extend(with_data["intervals"])
    return merge_intervals(
        pool,
        max_gap=0.0,
        label_override=params["output_label"],
        keep_metadata=False,
    )


def _op_intersect(
    base: list[dict[str, Any]],
    with_data: dict[str, Any] | None,
    params: dict[str, Any],
) -> list[dict[str, Any]]:
    if with_data is None:
        raise SegError("USAGE_INVALID", "--op intersect 需要 --with", hint="传入 intervals.json 或 evidence.json")
    left = merge_intervals(base, keep_metadata=False)
    right = merge_intervals(with_data["intervals"], keep_metadata=False)
    result: list[dict[str, Any]] = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        start = max(float(left[i]["start"]), float(right[j]["start"]))
        end = min(float(left[i]["end"]), float(right[j]["end"]))
        if end > start + EPS:
            result.append(make_interval(start, end, params["output_label"]))
        if float(left[i]["end"]) <= float(right[j]["end"]) + EPS:
            i += 1
        else:
            j += 1
    return result


def _op_subtract(
    base: list[dict[str, Any]],
    with_data: dict[str, Any] | None,
    params: dict[str, Any],
) -> list[dict[str, Any]]:
    if with_data is None:
        raise SegError("USAGE_INVALID", "--op subtract 需要 --with", hint="传入 intervals.json 或 evidence.json")
    left = merge_intervals(base, keep_metadata=False)
    right = merge_intervals(with_data["intervals"], keep_metadata=False)
    result: list[dict[str, Any]] = []
    for item in left:
        for start, end in _subtract_span(float(item["start"]), float(item["end"]), right):
            result.append(make_interval(start, end, params["output_label"]))
    return result


def _op_complement(
    base: list[dict[str, Any]], base_range: list[float] | None, params: dict[str, Any]
) -> list[dict[str, Any]]:
    universe = params["explicit_range"] if params["explicit_range"] is not None else base_range
    if universe is None:
        raise SegError(
            "USAGE_INVALID",
            "--op complement 需要 --range，或输入 intervals.json 自带 range",
            hint="传入 --range start:end 指定补集所在的范围",
        )
    covered = merge_intervals(clip_intervals(base, list(universe)), keep_metadata=False)
    result: list[dict[str, Any]] = []
    for start, end in _subtract_span(float(universe[0]), float(universe[1]), covered):
        result.append(make_interval(start, end, params["output_label"]))
    return result


def _op_gaps(base: list[dict[str, Any]], params: dict[str, Any]) -> list[dict[str, Any]]:
    ordered = merge_intervals(base, keep_metadata=False)
    result: list[dict[str, Any]] = []
    for prev, nxt in zip(ordered, ordered[1:], strict=False):
        if float(nxt["start"]) > float(prev["end"]) + EPS:
            result.append(make_interval(float(prev["end"]), float(nxt["start"]), params["output_label"]))
    return result


def _op_merge(base: list[dict[str, Any]], params: dict[str, Any]) -> list[dict[str, Any]]:
    return merge_intervals(
        base,
        max_gap=float(params["max_gap"]),
        label_override=params["output_label"],
        keep_metadata=True,
    )


def _op_filter(base: list[dict[str, Any]], params: dict[str, Any]) -> list[dict[str, Any]]:
    filters = {
        "labels": params["filter_labels"],
        "min_score": params["min_score"],
        "min_duration": params["min_duration"],
        "max_duration": params["max_duration"],
    }
    selected = apply_filters(list(base), filters)
    return split_and_merge_overlaps(selected)


def _op_pad(
    base: list[dict[str, Any]],
    base_range: list[float] | None,
    explicit_range: tuple[float, float] | None,
    params: dict[str, Any],
    warnings: list[str],
) -> list[dict[str, Any]]:
    clamp_range = list(explicit_range) if explicit_range is not None else base_range
    if clamp_range is None:
        warnings.append("缺少 --range 且输入无 range，pad 结果未钳制到范围")
    before = float(params["pad_before"])
    after = float(params["pad_after"])
    padded: list[dict[str, Any]] = []
    for item in base:
        start = float(item["start"]) - before
        end = float(item["end"]) + after
        if clamp_range is not None:
            start = max(start, float(clamp_range[0]))
            end = min(end, float(clamp_range[1]))
        if end <= start + EPS:
            continue
        padded.append(
            make_interval(
                start,
                end,
                item.get("label"),
                float(item["score"]) if item.get("score") is not None else None,
                item.get("data"),
            )
        )
    return merge_intervals(
        padded,
        max_gap=0.0,
        label_override=params["output_label"],
        keep_metadata=True,
    )


def _boundaries(with_data: dict[str, Any]) -> list[float]:
    if with_data["kind"] == "evidence":
        boundaries = list(with_data["points"])
    else:
        boundaries = []
        for item in with_data["intervals"]:
            boundaries.append(float(item["start"]))
            boundaries.append(float(item["end"]))
    return sorted(set(round_time(value) for value in boundaries))


def _nearest_boundary(value: float, boundaries: list[float], tolerance: float) -> float:
    best = value
    best_distance = tolerance + EPS
    for boundary in boundaries:
        distance = abs(boundary - value)
        if distance < best_distance:
            best = boundary
            best_distance = distance
    return best


def _op_snap(
    base: list[dict[str, Any]],
    with_data: dict[str, Any] | None,
    params: dict[str, Any],
    warnings: list[str],
) -> list[dict[str, Any]]:
    if with_data is None:
        raise SegError(
            "USAGE_INVALID", "--op snap 需要 --with", hint="传入 intervals.json 或含 point 事件的 evidence.json"
        )
    boundaries = _boundaries(with_data)
    if not boundaries:
        warnings.append("--with 未提供可用边界（evidence 需包含 point 事件），snap 未改动区间")
        return base
    tolerance = float(params["tolerance"])
    ordered = split_and_merge_overlaps(base)
    result: list[dict[str, Any]] = []
    for index, item in enumerate(ordered):
        original_start = float(item["start"])
        original_end = float(item["end"])
        snapped_start = _nearest_boundary(original_start, boundaries, tolerance)
        snapped_end = _nearest_boundary(original_end, boundaries, tolerance)
        candidate_ok = snapped_end > snapped_start + EPS
        previous_end = float(result[-1]["end"]) if result else None
        if candidate_ok and previous_end is not None and snapped_start < previous_end - EPS:
            candidate_ok = False
        next_start = float(ordered[index + 1]["start"]) if index + 1 < len(ordered) else None
        if candidate_ok and next_start is not None and snapped_end > next_start + EPS:
            candidate_ok = False
        if not candidate_ok:
            warnings.append(f"intervals[{index}] 吸附后区间非法或与相邻区间重叠，已放弃该次吸附")
            result.append(
                make_interval(
                    original_start,
                    original_end,
                    item.get("label"),
                    float(item["score"]) if item.get("score") is not None else None,
                )
            )
            continue
        result.append(
            make_interval(
                snapped_start,
                snapped_end,
                item.get("label"),
                float(item["score"]) if item.get("score") is not None else None,
            )
        )
    return result


def _run_op(
    base: list[dict[str, Any]],
    base_range: list[float] | None,
    with_data: dict[str, Any] | None,
    params: dict[str, Any],
    warnings: list[str],
) -> list[dict[str, Any]]:
    op = params["op"]
    if op == "union":
        return _op_union(base, with_data, params)
    if op == "intersect":
        return _op_intersect(base, with_data, params)
    if op == "subtract":
        return _op_subtract(base, with_data, params)
    if op == "complement":
        return _op_complement(base, base_range, params)
    if op == "gaps":
        return _op_gaps(base, params)
    if op == "merge":
        return _op_merge(base, params)
    if op == "filter":
        return _op_filter(base, params)
    if op == "pad":
        return _op_pad(base, base_range, params["explicit_range"], params, warnings)
    return _op_snap(base, with_data, params, warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("calc", help="通用区间运算（并/交/差/补集/间隔/合并/过滤/外扩/吸附）")
    parser.add_argument("--op", required=True, choices=_OPS, help="区间运算类型")
    parser.add_argument("--input", required=True, help="输入 intervals.json")
    parser.add_argument("--with", dest="with_path", default=None, help="第二个 intervals.json 或 evidence.json")
    parser.add_argument("--range", dest="range_text", default=None, help="目标/输出范围 start:end")
    parser.add_argument("--label", default=None, help="输出标签；filter 时作为过滤标签（逗号分隔）")
    parser.add_argument("--min-duration", default=None, help="最小区间时长（秒）")
    parser.add_argument("--max-duration", default=None, help="最大区间时长（秒）")
    parser.add_argument("--min-score", default=None, help="最小 score（0–1）")
    parser.add_argument("--max-gap", default=None, help="merge 可桥接的最大间隔（秒，默认 0）")
    parser.add_argument("--pad-before", default=None, help="pad 向左外扩秒数（默认 0）")
    parser.add_argument("--pad-after", default=None, help="pad 向右外扩秒数（默认 0）")
    parser.add_argument("--tolerance", default=None, help="snap 吸附容差（秒，默认 0.3）")
    parser.add_argument("--out", required=True, help="输出 intervals.json 路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    params = _parse_params(args)
    op = params["op"]
    if op in _WITH_REQUIRED and args.with_path is None:
        raise SegError(
            "USAGE_INVALID",
            f"--op {op} 需要 --with",
            hint="传入 intervals.json 或 evidence.json 作为 --with",
        )
    base = load_intervals_file(args.input)
    warnings: list[str] = list(base.get("warnings", []))
    with_data: dict[str, Any] | None = None
    if args.with_path is not None:
        with_data = load_with_file(args.with_path)
        check_sources_match(base.get("source"), with_data.get("source"))
        warnings.extend(with_data.get("warnings", []))
    explicit = params["explicit_range"]
    if with_data is not None and op not in {"complement", "gaps", "merge", "filter", "pad"}:
        out_range = intersect_ranges(base.get("range"), with_data.get("range"), explicit)
    elif explicit is not None:
        out_range = [round_time(explicit[0]), round_time(explicit[1])]
    else:
        out_range = base.get("range")
    result = _run_op(base["intervals"], base.get("range"), with_data, params, warnings)
    payload = finalize_intervals(
        result,
        source=base.get("source"),
        range_pair=out_range,
        warnings=dedupe_warnings(warnings),
    )
    out = write_json(args.out, payload, force=bool(args.force))
    summary = {
        "op": op,
        "input_count": len(base["intervals"]),
        "output_count": len(payload["intervals"]),
    }
    return success_envelope(out=out, summary=summary, warnings=payload["warnings"])
