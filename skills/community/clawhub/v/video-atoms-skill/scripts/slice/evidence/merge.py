"""evidence.merge：合并同源同区间的多份 evidence.json（不重新解码）。"""

from __future__ import annotations

import argparse
import copy
import os
from pathlib import Path
from typing import Any

from ..contracts import abs_path, load_json, round_score, round_time, write_json
from ..defaults import PRODUCERS
from ..errors import SegError

_BASE_STATS_KEYS = {"duration", "fps", "width", "height", "has_audio", "config_override"}


def _sort_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        items,
        key=lambda item: (
            round_time(float(item.get("start", 0.0))),
            round_time(float(item.get("end", 0.0))),
            str(item.get("type", "")),
            str(item.get("label", "")),
            str(item.get("severity") or ""),
            round_score(float(item["score"])) if item.get("score") is not None else -1.0,
        ),
    )


def _normalized_path(value: str) -> str:
    try:
        return os.path.normcase(os.path.normpath(str(Path(value).expanduser().resolve())))
    except OSError:
        return os.path.normcase(os.path.normpath(str(value)))


def _load_evidence(path_value: str) -> dict[str, Any]:
    payload = load_json(path_value)
    if not isinstance(payload, dict) or payload.get("kind") != "evidence" or payload.get("version") != 1:
        raise SegError(
            "INPUT_INVALID",
            f"不是合法的 evidence.json：{Path(path_value).name}",
            hint="传入 kind=evidence、version=1 的 evidence 产物",
            details={"path": abs_path(path_value)},
        )
    required = ("source", "range", "producers", "items", "series", "stats", "warnings")
    missing = [key for key in required if key not in payload]
    if missing:
        raise SegError(
            "INPUT_INVALID",
            f"evidence.json 缺少字段：{', '.join(missing)}",
            hint="使用 detect 原子生成的完整 evidence.json",
            details={"path": abs_path(path_value), "missing": missing},
        )
    for key in ("producers", "items", "warnings"):
        if not isinstance(payload[key], list):
            raise SegError(
                "INPUT_INVALID",
                f"evidence.json 的 {key} 类型非法",
                details={"path": abs_path(path_value)},
            )
    for key in ("series", "stats"):
        if not isinstance(payload[key], dict):
            raise SegError(
                "INPUT_INVALID",
                f"evidence.json 的 {key} 类型非法",
                details={"path": abs_path(path_value)},
            )
    range_value = payload["range"]
    if (
        not isinstance(range_value, (list, tuple))
        or len(range_value) != 2
        or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in range_value)
    ):
        raise SegError(
            "INPUT_INVALID",
            "evidence.json 的 range 必须为 [start, end] 数值数组",
            details={"path": abs_path(path_value), "range": range_value},
        )
    for producer in payload["producers"]:
        if producer not in PRODUCERS:
            raise SegError(
                "INPUT_INVALID",
                f"evidence.json 含未知 producer：{producer}",
                details={"path": abs_path(path_value), "producer": producer},
            )
    return payload


def _check_compat(
    payload: dict[str, Any],
    path_value: str,
    source: str,
    source_key: str,
    range_start: float,
    range_end: float,
    tolerance: float,
    base_stats: dict[str, Any],
) -> None:
    if _normalized_path(str(payload["source"])) != source_key:
        raise SegError(
            "INPUT_INVALID",
            "evidence source 不一致，不能合并",
            hint="只合并同一源媒体生成的 evidence.json",
            details={"expected": source, "actual": payload["source"], "path": abs_path(path_value)},
        )
    other_range = (float(payload["range"][0]), float(payload["range"][1]))
    if abs(other_range[0] - range_start) > tolerance + 1e-9 or abs(other_range[1] - range_end) > tolerance + 1e-9:
        raise SegError(
            "INPUT_INVALID",
            "evidence range 不一致，不能合并",
            hint="只合并同一次检测区间的 evidence；局部区间结果请分别保留",
            details={
                "expected": [range_start, range_end],
                "actual": list(other_range),
                "tolerance": tolerance,
                "path": abs_path(path_value),
            },
        )
    for key in ("duration", "fps", "width", "height", "has_audio"):
        if base_stats.get(key) != payload["stats"].get(key):
            raise SegError(
                "INPUT_INVALID",
                f"evidence 元信息冲突：stats.{key}",
                hint="只合并同源、同媒体元信息的 evidence.json",
                details={
                    "path": abs_path(path_value),
                    "key": key,
                    "expected": base_stats.get(key),
                    "actual": payload["stats"].get(key),
                },
            )


def _merge_producers(payload: dict[str, Any], producers_set: set[str], path_value: str) -> None:
    for producer in payload["producers"]:
        if producer in producers_set:
            raise SegError(
                "INPUT_INVALID",
                f"producer 重复：{producer}",
                hint="同一 producer 只保留一份 evidence；不要合并重复检测结果",
                details={"producer": producer, "path": abs_path(path_value)},
            )
        producers_set.add(producer)


def _merge_series(payload: dict[str, Any], series: dict[str, Any], path_value: str) -> None:
    for key, value in payload["series"].items():
        if key in series:
            raise SegError(
                "INPUT_INVALID",
                f"series 键重复：{key}",
                hint="同一 series 只保留一份 evidence；不要合并重复检测结果",
                details={"series": key, "path": abs_path(path_value)},
            )
        series[key] = copy.deepcopy(value)


def _merge_stats(
    payload: dict[str, Any],
    stats: dict[str, Any],
    config_override: Any,
    path_value: str,
) -> Any:
    config_value = payload["stats"].get("config_override")
    if config_value is not None:
        if config_override is not None and config_value != config_override:
            raise SegError(
                "INPUT_INVALID",
                "evidence 的 config_override 冲突",
                hint="用相同 --config 重新生成待合并的 evidence.json",
                details={"path": abs_path(path_value), "config_override": config_value},
            )
        config_override = copy.deepcopy(config_value)
    for key, value in payload["stats"].items():
        if key in _BASE_STATS_KEYS:
            continue
        if key in stats:
            if stats[key] != value:
                raise SegError(
                    "INPUT_INVALID",
                    f"stats.{key} 冲突",
                    hint="同一统计键只保留一份 evidence；不要合并重复检测结果",
                    details={"stats": key, "path": abs_path(path_value)},
                )
            continue
        stats[key] = copy.deepcopy(value)
    return config_override


def _merge_warnings(payload: dict[str, Any], warnings: list[str], seen_warnings: set[str]) -> None:
    for warning in payload["warnings"]:
        text = str(warning)
        if text not in seen_warnings:
            seen_warnings.add(text)
            warnings.append(text)


def merge_evidence(input_paths: list[str], out_path: str, *, force: bool) -> dict[str, Any]:
    if len(input_paths) < 1:
        raise SegError("USAGE_INVALID", "至少需要一份 evidence.json 输入", hint="传入一个或多个 evidence.json")
    payloads = [_load_evidence(path) for path in input_paths]
    first = payloads[0]
    source = str(first["source"])
    source_key = _normalized_path(source)
    range_start = float(first["range"][0])
    range_end = float(first["range"][1])
    base_stats: dict[str, Any] = first["stats"]
    fps_value = base_stats.get("fps")
    tolerance = (1.0 / float(fps_value)) if isinstance(fps_value, (int, float)) and float(fps_value) > 0 else 1e-6

    producers_set: set[str] = set()
    items: list[dict[str, Any]] = []
    series: dict[str, Any] = {}
    stats: dict[str, Any] = {
        "duration": base_stats.get("duration"),
        "fps": base_stats.get("fps"),
        "width": base_stats.get("width"),
        "height": base_stats.get("height"),
        "has_audio": base_stats.get("has_audio"),
    }
    config_override: Any = None
    warnings: list[str] = []
    seen_warnings: set[str] = set()

    for index, payload in enumerate(payloads):
        path_value = input_paths[index]
        _check_compat(payload, path_value, source, source_key, range_start, range_end, tolerance, base_stats)
        _merge_producers(payload, producers_set, path_value)
        items.extend(copy.deepcopy(payload["items"]))
        _merge_series(payload, series, path_value)
        config_override = _merge_stats(payload, stats, config_override, path_value)
        _merge_warnings(payload, warnings, seen_warnings)

    if config_override is not None:
        stats["config_override"] = config_override
    merged: dict[str, Any] = {
        "kind": "evidence",
        "version": 1,
        "source": source,
        "range": [round_time(range_start), round_time(range_end)],
        "producers": [name for name in PRODUCERS if name in producers_set],
        "items": _sort_items(items),
        "series": {key: series[key] for key in sorted(series)},
        "stats": stats,
        "warnings": warnings,
    }
    out_abs = write_json(Path(out_path), merged, force=force)
    summary = {
        "source": merged["source"],
        "range": merged["range"],
        "producers": merged["producers"],
        "item_count": len(merged["items"]),
        "warning_count": len(merged["warnings"]),
    }
    return {
        "ok": True,
        "out": out_abs,
        "out_dir": None,
        "summary": summary,
        "warnings": list(merged["warnings"]),
    }


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("merge", help="合并同源多份 evidence.json")
    parser.add_argument("inputs", nargs="+", help="待合并的 evidence.json 路径")
    parser.add_argument("--out", required=True, help="输出 evidence.json 路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return merge_evidence(list(args.inputs), str(args.out), force=bool(args.force))
