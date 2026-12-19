"""intervals 共享基础：intervals.json 读写校验、过滤参数与区间规范化工具。"""

from __future__ import annotations

import copy
import math
import os
from pathlib import Path
from typing import Any, TypeGuard

from ..contracts import abs_path, load_json, round_score, round_time, write_json
from ..errors import SegError

EPS = 1e-9


def is_number(value: Any) -> TypeGuard[int | float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def parse_float_option(value: str | None, name: str) -> float | None:
    """解析可选浮点参数；非法或非有限值报 USAGE_INVALID。"""
    if value is None:
        return None
    try:
        parsed = float(value)
    except ValueError as exc:
        raise SegError("USAGE_INVALID", f"{name} 必须是数字：{value}", details={"value": value}) from exc
    if not math.isfinite(parsed):
        raise SegError("USAGE_INVALID", f"{name} 必须是有限数字：{value}", details={"value": value})
    return parsed


def parse_label_set(text: str | None) -> set[str] | None:
    if text is None:
        return None
    parts = [part.strip() for part in text.split(",")]
    if not parts or any(not part for part in parts):
        raise SegError(
            "USAGE_INVALID",
            f"--label 格式无效：{text!r}",
            hint="使用逗号分隔的标签名，例如 silence,clipping",
            details={"value": text},
        )
    return set(parts)


def parse_filters(args: Any) -> dict[str, Any]:
    """统一解析 --label/--min-score/--min-duration/--max-duration。"""
    labels = parse_label_set(getattr(args, "label", None))
    min_score = parse_float_option(getattr(args, "min_score", None), "--min-score")
    min_duration = parse_float_option(getattr(args, "min_duration", None), "--min-duration")
    max_duration = parse_float_option(getattr(args, "max_duration", None), "--max-duration")
    if min_score is not None and not (0.0 <= min_score <= 1.0):
        raise SegError("USAGE_INVALID", "--min-score 必须在 [0, 1] 内", details={"value": min_score})
    if min_duration is not None and min_duration < 0:
        raise SegError("USAGE_INVALID", "--min-duration 不能为负数", details={"value": min_duration})
    if max_duration is not None and max_duration < 0:
        raise SegError("USAGE_INVALID", "--max-duration 不能为负数", details={"value": max_duration})
    if min_duration is not None and max_duration is not None and min_duration > max_duration + EPS:
        raise SegError(
            "USAGE_INVALID",
            "--min-duration 不能大于 --max-duration",
            details={"min_duration": min_duration, "max_duration": max_duration},
        )
    return {
        "labels": labels,
        "min_score": min_score,
        "min_duration": min_duration,
        "max_duration": max_duration,
    }


def apply_filters(intervals: list[dict[str, Any]], filters: dict[str, Any]) -> list[dict[str, Any]]:
    labels: set[str] | None = filters["labels"]
    min_score: float | None = filters["min_score"]
    min_duration: float | None = filters["min_duration"]
    max_duration: float | None = filters["max_duration"]
    result: list[dict[str, Any]] = []
    for item in intervals:
        if labels is not None and (item["label"] is None or item["label"] not in labels):
            continue
        if min_score is not None:
            score = item["score"]
            if score is None or float(score) < min_score - EPS:
                continue
        duration = float(item["end"]) - float(item["start"])
        if min_duration is not None and duration < min_duration - EPS:
            continue
        if max_duration is not None and duration > max_duration + EPS:
            continue
        result.append(item)
    return result


def make_interval(
    start: float,
    end: float,
    label: str | None = None,
    score: float | None = None,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "start": round_time(start),
        "end": round_time(end),
        "label": label,
        "score": round_score(score) if score is not None else None,
        "data": copy.deepcopy(data) if isinstance(data, dict) else {},
    }


def sort_intervals(intervals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(intervals, key=lambda item: (float(item["start"]), float(item["end"])))


def _validate_range_value(value: Any, path_label: str) -> list[float] | None:
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2 or not all(is_number(v) for v in value):
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 range 必须为 null 或 [start, end] 数值数组",
            hint="检查 intervals.json 顶层 range 字段",
            details={"path": path_label, "range": value},
        )
    start = float(value[0])
    end = float(value[1])
    if start < -EPS or end <= start + EPS:
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 range 无效：需满足 0 <= start < end",
            details={"path": path_label, "range": [start, end]},
        )
    return [round_time(start), round_time(end)]


def validate_source_value(value: Any, path_label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 source 必须为 null 或绝对路径字符串",
            details={"path": path_label, "source": value},
        )
    if not Path(value).expanduser().is_absolute():
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 source 不是绝对路径：{value}",
            details={"path": path_label, "source": value},
        )
    return value


def _validate_interval_entry(entry: Any, path_label: str, index: int) -> dict[str, Any]:
    if not isinstance(entry, dict):
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 intervals[{index}] 不是对象",
            details={"path": path_label, "index": index},
        )
    start = entry.get("start")
    end = entry.get("end")
    if not is_number(start) or not is_number(end):
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 intervals[{index}] start/end 必须是数字",
            details={"path": path_label, "index": index},
        )
    if float(start) < -EPS or float(end) <= float(start) + EPS:
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 intervals[{index}] 需满足 0 <= start < end",
            hint="intervals.json 只表达 start < end 的区间；点事件请保留在 evidence.json 中",
            details={"path": path_label, "index": index, "start": start, "end": end},
        )
    label = entry.get("label")
    if label is not None and not isinstance(label, str):
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 intervals[{index}].label 必须为字符串或 null",
            details={"path": path_label, "index": index},
        )
    score = entry.get("score")
    if score is not None and (not is_number(score) or not (0.0 <= float(score) <= 1.0)):
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 intervals[{index}].score 必须为 0–1 数字或 null",
            details={"path": path_label, "index": index, "score": score},
        )
    data = entry.get("data", {})
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise SegError(
            "INPUT_INVALID",
            f"{path_label} 的 intervals[{index}].data 必须是对象",
            details={"path": path_label, "index": index},
        )
    return make_interval(float(start), float(end), label, float(score) if score is not None else None, data)


def validate_intervals_payload(payload: Any, path_label: str) -> dict[str, Any]:
    """校验 intervals 对象并返回规整后的副本；结构非法报 INPUT_INVALID。"""
    if not isinstance(payload, dict) or payload.get("kind") != "intervals" or payload.get("version") != 1:
        raise SegError(
            "INPUT_INVALID",
            f"不是合法的 intervals.json：{Path(path_label).name}",
            hint="传入 kind=intervals、version=1 的 intervals 产物",
            details={"path": abs_path(path_label)},
        )
    items = payload.get("intervals")
    if not isinstance(items, list):
        raise SegError(
            "INPUT_INVALID",
            "intervals.json 缺少 intervals 数组",
            details={"path": abs_path(path_label)},
        )
    warnings_raw = payload.get("warnings", [])
    if not isinstance(warnings_raw, list):
        raise SegError("INPUT_INVALID", "intervals.json 的 warnings 必须是数组", details={"path": abs_path(path_label)})
    warnings = [str(w) for w in warnings_raw]
    source = validate_source_value(payload.get("source"), path_label)
    range_value = _validate_range_value(payload.get("range"), path_label)
    intervals = [_validate_interval_entry(entry, path_label, index) for index, entry in enumerate(items)]
    return {
        "kind": "intervals",
        "version": 1,
        "source": source,
        "range": range_value,
        "intervals": sort_intervals(intervals),
        "warnings": warnings,
    }


def load_intervals_file(path_value: str) -> dict[str, Any]:
    payload = load_json(path_value)
    return validate_intervals_payload(payload, path_value)


def _evidence_items_to_intervals(items: list[Any], path_label: str) -> tuple[list[dict[str, Any]], list[float]]:
    intervals: list[dict[str, Any]] = []
    points: list[float] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise SegError(
                "INPUT_INVALID",
                f"{path_label} 的 items[{index}] 不是对象",
                details={"path": path_label, "index": index},
            )
        item_type = item.get("type")
        start = item.get("start")
        end = item.get("end")
        if not is_number(start) or not is_number(end):
            raise SegError(
                "INPUT_INVALID",
                f"{path_label} 的 items[{index}] start/end 必须是数字",
                details={"path": path_label, "index": index},
            )
        if item_type == "point":
            if abs(float(end) - float(start)) > EPS:
                raise SegError(
                    "INPUT_INVALID",
                    f"{path_label} 的 items[{index}] 为 point 但 start != end",
                    details={"path": path_label, "index": index},
                )
            points.append(round_time(float(start)))
            continue
        if item_type != "interval":
            raise SegError(
                "INPUT_INVALID",
                f"{path_label} 的 items[{index}].type 非法：{item_type}",
                details={"path": path_label, "index": index},
            )
        if float(end) <= float(start) + EPS:
            raise SegError(
                "INPUT_INVALID",
                f"{path_label} 的 items[{index}] 为 interval 但 start >= end",
                details={"path": path_label, "index": index},
            )
        label = item.get("label")
        score = item.get("score")
        if label is not None and not isinstance(label, str):
            raise SegError("INPUT_INVALID", f"{path_label} 的 items[{index}].label 类型非法", details={"index": index})
        if score is not None and (not is_number(score) or not (0.0 <= float(score) <= 1.0)):
            raise SegError(
                "INPUT_INVALID", f"{path_label} 的 items[{index}].score 类型或范围非法", details={"index": index}
            )
        data = item.get("data") if isinstance(item.get("data"), dict) else {}
        intervals.append(
            make_interval(float(start), float(end), label, float(score) if score is not None else None, data)
        )
    return intervals, points


def load_evidence_for_intervals(path_value: str) -> dict[str, Any]:
    payload = load_json(path_value)
    if not isinstance(payload, dict) or payload.get("kind") != "evidence" or payload.get("version") != 1:
        raise SegError(
            "INPUT_INVALID",
            f"不是合法的 evidence.json：{Path(path_value).name}",
            hint="传入 kind=evidence、version=1 的 evidence 产物",
            details={"path": abs_path(path_value)},
        )
    source = validate_source_value(payload.get("source"), path_value)
    range_value = _validate_range_value(payload.get("range"), path_value)
    items = payload.get("items")
    if not isinstance(items, list):
        raise SegError("INPUT_INVALID", "evidence.json 缺少 items 数组", details={"path": abs_path(path_value)})
    intervals, points = _evidence_items_to_intervals(items, path_value)
    warnings_raw = payload.get("warnings", [])
    warnings = [str(w) for w in warnings_raw] if isinstance(warnings_raw, list) else []
    return {
        "kind": "evidence",
        "source": source,
        "range": range_value,
        "intervals": sort_intervals(intervals),
        "points": points,
        "warnings": warnings,
    }


def load_with_file(path_value: str) -> dict[str, Any]:
    """读取 --with：intervals.json 或 evidence.json。"""
    payload = load_json(path_value)
    kind = payload.get("kind") if isinstance(payload, dict) else None
    if kind == "intervals":
        base = load_intervals_file(path_value)
        return {**base, "points": []}
    if kind == "evidence":
        return load_evidence_for_intervals(path_value)
    raise SegError(
        "INPUT_INVALID",
        f"--with 只接受 intervals.json 或 evidence.json：{Path(path_value).name}",
        hint="传入 intervals.json 或 evidence.json 作为 --with",
        details={"path": abs_path(path_value), "kind": kind},
    )


def normalized_source(value: str | None) -> str | None:
    if value is None:
        return None
    if value == "":
        return ""
    try:
        return os.path.normcase(os.path.normpath(str(Path(value).expanduser().resolve())))
    except OSError:
        return os.path.normcase(os.path.normpath(str(value)))


def check_sources_match(source_a: str | None, source_b: str | None) -> None:
    if normalized_source(source_a) != normalized_source(source_b):
        raise SegError(
            "INPUT_INVALID",
            "输入区间与 --with 的 source 不一致",
            hint="只对同一源媒体的区间做运算；手写区间请设置相同的 source（或都为 null）",
            details={"input_source": source_a, "with_source": source_b},
        )


def intersect_ranges(
    range_a: list[float] | None,
    range_b: list[float] | None,
    explicit: tuple[float, float] | None,
) -> list[float] | None:
    """计算输出 range：显式 --range 优先；否则单边继承、双边取交集。"""
    if explicit is not None:
        return [round_time(explicit[0]), round_time(explicit[1])]
    if range_a is None:
        return range_b
    if range_b is None:
        return range_a
    start = max(float(range_a[0]), float(range_b[0]))
    end = min(float(range_a[1]), float(range_b[1]))
    if end <= start + EPS:
        raise SegError(
            "INPUT_RANGE",
            "两个输入的 range 无交集",
            hint="确认两个产物来自同一时间范围，或显式传入 --range 指定目标范围",
            details={"input_range": range_a, "with_range": range_b},
        )
    return [round_time(start), round_time(end)]


def clip_intervals(
    intervals: list[dict[str, Any]], range_pair: list[float] | tuple[float, float] | None
) -> list[dict[str, Any]]:
    if range_pair is None:
        return intervals
    low, high = float(range_pair[0]), float(range_pair[1])
    result: list[dict[str, Any]] = []
    for item in intervals:
        start = max(float(item["start"]), low)
        end = min(float(item["end"]), high)
        if end <= start + EPS:
            continue
        updated = dict(item)
        updated["start"] = round_time(start)
        updated["end"] = round_time(end)
        result.append(updated)
    return result


def merge_intervals(
    intervals: list[dict[str, Any]],
    *,
    max_gap: float = 0.0,
    label_override: str | None = None,
    keep_metadata: bool = True,
) -> list[dict[str, Any]]:
    """按 start 排序合并重叠/相接/小间隔区间；保留最早区间的 label 与最大 score。"""
    ordered = sort_intervals(intervals)
    merged: list[dict[str, Any]] = []
    for item in ordered:
        if not merged:
            merged.append(dict(item))
            continue
        current = merged[-1]
        if float(item["start"]) <= float(current["end"]) + max_gap + EPS:
            current["end"] = round_time(max(float(current["end"]), float(item["end"])))
            if keep_metadata:
                current["score"] = _max_score(current.get("score"), item.get("score"))
            continue
        merged.append(dict(item))
    for item in merged:
        if label_override is not None:
            item["label"] = label_override
        elif not keep_metadata:
            item["label"] = None
        if not keep_metadata:
            item["score"] = None
        item["data"] = {}
    return merged


def _max_score(score_a: float | None, score_b: float | None) -> float | None:
    if score_a is None:
        return score_b
    if score_b is None:
        return score_a
    return max(float(score_a), float(score_b))


def split_and_merge_overlaps(intervals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """保留型操作的规范化：排序并消除重叠（不桥接相邻区间）。"""
    ordered = sort_intervals(intervals)
    result: list[dict[str, Any]] = []
    for item in ordered:
        if not result or float(item["start"]) >= float(result[-1]["end"]) - EPS:
            result.append(dict(item))
            continue
        current = result[-1]
        current["end"] = round_time(max(float(current["end"]), float(item["end"])))
        current["score"] = _max_score(current.get("score"), item.get("score"))
    return result


def finalize_intervals(
    intervals: list[dict[str, Any]],
    *,
    source: str | None,
    range_pair: list[float] | None,
    warnings: list[str],
    clip: bool = True,
    merge_overlaps: bool = True,
) -> dict[str, Any]:
    prepared = clip_intervals(intervals, range_pair) if clip else intervals
    if merge_overlaps:
        prepared = split_and_merge_overlaps(prepared)
    else:
        prepared = sort_intervals(prepared)
    cleaned: list[dict[str, Any]] = []
    for item in prepared:
        start = round_time(float(item["start"]))
        end = round_time(float(item["end"]))
        if end <= start + EPS:
            continue
        cleaned.append(
            {
                "start": start,
                "end": end,
                "label": item.get("label"),
                "score": round_score(float(item["score"])) if item.get("score") is not None else None,
                "data": {},
            }
        )
    return {
        "kind": "intervals",
        "version": 1,
        "source": source,
        "range": range_pair,
        "intervals": cleaned,
        "warnings": _dedupe(warnings),
    }


def _dedupe(warnings: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for warning in warnings:
        if warning not in seen:
            seen.add(warning)
            result.append(warning)
    return result


def dedupe_warnings(warnings: list[str]) -> list[str]:
    return _dedupe(warnings)


def save_intervals(path_value: str, payload: dict[str, Any], *, force: bool, summary: dict[str, Any]) -> dict[str, Any]:
    from ..contracts import success_envelope

    out = write_json(path_value, payload, force=force)
    return success_envelope(out=out, summary=summary, warnings=payload["warnings"])
