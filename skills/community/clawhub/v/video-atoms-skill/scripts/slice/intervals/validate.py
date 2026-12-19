"""intervals.validate：校验 intervals.json 的结构、顺序与范围。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..contracts import abs_path, load_json, parse_range, success_envelope, write_json
from ..errors import SegError
from .common import EPS, is_number


def _check_header(payload: Any) -> tuple[list[str], list[Any], list[float] | None, list[str]]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["顶层必须是 JSON 对象"], [], None, []
    if payload.get("kind") != "intervals":
        errors.append("kind 必须为 intervals")
    if payload.get("version") != 1:
        errors.append("version 必须为 1")
    items = payload.get("intervals")
    if not isinstance(items, list):
        errors.append("intervals 必须为数组")
        items = []
    source = payload.get("source")
    if source is not None and (not isinstance(source, str) or not Path(source).expanduser().is_absolute()):
        errors.append("source 必须为 null 或绝对路径字符串")
    file_range = _check_file_range(payload.get("range"), errors)
    warnings_raw = payload.get("warnings", [])
    if isinstance(warnings_raw, list):
        warnings = [str(warning) for warning in warnings_raw]
    else:
        errors.append("warnings 必须为数组")
        warnings = []
    return errors, list(items), file_range, warnings


def _check_file_range(value: Any, errors: list[str]) -> list[float] | None:
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2 or not all(is_number(v) for v in value):
        errors.append("range 必须为 null 或 [start, end] 数值数组")
        return None
    start = float(value[0])
    end = float(value[1])
    if start < -EPS or end <= start + EPS:
        errors.append("range 无效：需满足 0 <= start < end")
        return None
    return [start, end]


def _check_item_fields(entry: Any, index: int, errors: list[str]) -> tuple[float, float, dict[str, Any]] | None:
    if not isinstance(entry, dict):
        errors.append(f"intervals[{index}]: 必须是对象")
        return None
    start = entry.get("start")
    end = entry.get("end")
    if not is_number(start) or not is_number(end):
        errors.append(f"intervals[{index}]: start/end 必须是数字")
        return None
    start_f = float(start)
    end_f = float(end)
    if start_f < -EPS:
        errors.append(f"intervals[{index}]: start={start_f} 不能为负数")
    if end_f <= start_f + EPS:
        errors.append(f"intervals[{index}]: start={start_f} 必须小于 end={end_f}")
    label = entry.get("label")
    if label is not None and not isinstance(label, str):
        errors.append(f"intervals[{index}]: label 必须为字符串或 null")
    score = entry.get("score")
    if score is not None and (not is_number(score) or not (0.0 <= float(score) <= 1.0)):
        errors.append(f"intervals[{index}]: score 必须为 0–1 数字或 null")
    data = entry.get("data", {})
    if data is not None and not isinstance(data, dict):
        errors.append(f"intervals[{index}]: data 必须为对象")
    return start_f, end_f, entry


def _check_item_order(
    bounds: tuple[float, float],
    index: int,
    previous: tuple[float, float] | None,
    errors: list[str],
) -> tuple[float, float]:
    start_f, end_f = bounds
    if previous is not None:
        prev_start, prev_end = previous
        if start_f < prev_start - EPS or (abs(start_f - prev_start) <= EPS and end_f < prev_end - EPS):
            errors.append(
                f"intervals[{index}]: 未按 start/end 升序排列"
                f"（start={start_f}, end={end_f} 前一项 start={prev_start}, end={prev_end}）"
            )
    return start_f, end_f


def _check_items(items: list[Any], effective_range: list[float] | None) -> list[str]:
    errors: list[str] = []
    previous: tuple[float, float] | None = None
    for index, entry in enumerate(items):
        checked = _check_item_fields(entry, index, errors)
        if checked is None:
            continue
        start_f, end_f, _ = checked
        previous = _check_item_order((start_f, end_f), index, previous, errors)
        if effective_range is not None and end_f > start_f + EPS:
            low, high = effective_range
            if start_f < low - EPS or end_f > high + EPS:
                errors.append(f"intervals[{index}]: [{start_f}, {end_f}] 超出范围 [{low}, {high}]")
    return errors


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("validate", help="校验 intervals.json 的结构、顺序与范围")
    parser.add_argument("source", help="待校验的 intervals.json 路径")
    parser.add_argument("--range", dest="range_text", default=None, help="校验所用范围 start:end（覆盖文件自带 range）")
    parser.add_argument("--out", default=None, help="可选：写入校验结果 verify JSON 的路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有 --out 输出")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    payload = load_json(args.source)
    explicit = parse_range(args.range_text) if args.range_text is not None else None
    errors, items, file_range, warnings = _check_header(payload)
    effective_range = [explicit[0], explicit[1]] if explicit is not None else file_range
    errors.extend(_check_items(items, effective_range))
    result: dict[str, Any] = {
        "kind": "verify",
        "version": 1,
        "source": abs_path(args.source),
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
    }
    if errors:
        raise SegError(
            "INTERVALS_INVALID",
            f"区间列表校验失败：{len(errors)} 项错误",
            hint="修正 details.errors 中列出的问题后重新校验",
            details=result,
        )
    summary = {
        "valid": True,
        "interval_count": len(items),
        "error_count": 0,
        "warning_count": len(warnings),
    }
    if args.out is not None:
        out = write_json(args.out, result, force=bool(args.force))
        return success_envelope(out=out, summary=summary, warnings=warnings)
    return success_envelope(summary=summary, warnings=warnings, data=result)
