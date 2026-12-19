"""media.subtitle-retime：字幕按偏移/倍率/锚点映射重定时并转换格式。"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    check_input_file,
    cleanup_temp,
    ensure_output_absent,
    load_json,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import SUBTITLE_RETIME_OFFSET, SUBTITLE_RETIME_SCALE
from ..errors import SegError
from .burn_subtitles import _build_ass
from .subtitle_parse import parse_subtitle_file

_OUT_FORMATS = ("srt", "ass", "json")


def _as_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise SegError("INPUT_INVALID", f"{label} 必须是有限数字", details={"value": value})
    return float(value)


def _load_points(map_value: str | Path) -> tuple[list[tuple[float, float]], str]:
    map_path = Path(map_value)
    data = load_json(map_path)
    if not isinstance(data, dict) or set(data.keys()) != {"points"}:
        raise SegError(
            "INPUT_INVALID",
            "锚点 JSON 必须是仅含 points 的对象",
            hint='格式：{"points": [[from, to], ...]}',
            details={"path": abs_path(map_path), "errors": ["需要且仅需要 points 字段"]},
        )
    raw_points = data["points"]
    if not isinstance(raw_points, list) or len(raw_points) < 2:
        raise SegError(
            "INPUT_INVALID",
            "points 必须是至少 2 个 [from, to] 数值对的数组",
            details={"path": abs_path(map_path), "errors": ["points 长度不足或类型错误"]},
        )
    points: list[tuple[float, float]] = []
    for index, pair in enumerate(raw_points):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise SegError(
                "INPUT_INVALID",
                f"points 第 {index + 1} 项必须是 [from, to]",
                details={"path": abs_path(map_path), "errors": [f"points[{index}] 结构错误"]},
            )
        from_value = _as_number(pair[0], f"points[{index}][0]")
        to_value = _as_number(pair[1], f"points[{index}][1]")
        if points and (from_value <= points[-1][0] or to_value <= points[-1][1]):
            raise SegError(
                "INPUT_INVALID",
                "points 的 from 与 to 必须分别严格递增",
                details={"path": abs_path(map_path), "errors": [f"points[{index}] 非严格递增"]},
            )
        points.append((from_value, to_value))
    return points, abs_path(map_path)


def _map_time(value: float, points: list[tuple[float, float]]) -> float:
    if value <= points[0][0]:
        return points[0][1]
    if value >= points[-1][0]:
        return points[-1][1]
    for (from_a, to_a), (from_b, to_b) in zip(points, points[1:], strict=False):
        if from_a <= value <= from_b:
            return to_a + (value - from_a) * (to_b - to_a) / (from_b - from_a)
    return points[-1][1]


def _transform_one(
    sentence: dict[str, Any],
    index: int,
    *,
    points: list[tuple[float, float]] | None,
    offset: float,
    scale: float,
) -> tuple[float, float]:
    raw_start = float(sentence["start"])
    raw_end = float(sentence["end"])
    if points is not None:
        new_start = _map_time(raw_start, points)
        new_end = _map_time(raw_end, points)
    else:
        new_start = raw_start * scale + offset
        new_end = raw_end * scale + offset
    start = round_time(new_start)
    end = round_time(new_end)
    if start < -0.001:
        raise SegError(
            "INPUT_RANGE",
            f"第 {index + 1} 条字幕重定时后 start 为负：{start}",
            hint="减小负偏移或调整倍率/锚点",
            details={"index": index, "reason": "negative_start", "start": start},
        )
    if start < 0:
        start = 0.0
    if end <= start:
        raise SegError(
            "INPUT_RANGE",
            f"第 {index + 1} 条字幕重定时后 end <= start",
            hint="检查偏移/倍率/锚点是否导致时长压缩为 0",
            details={"index": index, "reason": "end<=start", "start": start, "end": end},
        )
    return start, end


def _retime_sentences(
    sentences: list[dict[str, Any]],
    *,
    points: list[tuple[float, float]] | None,
    offset: float,
    scale: float,
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    prev_end: float | None = None
    for index, sentence in enumerate(sentences):
        start, end = _transform_one(sentence, index, points=points, offset=offset, scale=scale)
        if prev_end is not None and start < prev_end - 0.0005:
            raise SegError(
                "INPUT_RANGE",
                f"第 {index + 1} 条字幕重定时后与上一条重叠",
                hint="检查锚点是否压缩了句间间隔",
                details={"index": index, "reason": "overlap", "prev_end": prev_end, "start": start},
            )
        result.append({"index": index, "start": start, "end": end, "text": str(sentence["text"])})
        prev_end = end
    return result


def _srt_time(seconds: float) -> str:
    total_ms = int(round(float(seconds) * 1000))
    hours, remainder = divmod(total_ms, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, ms = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _render_srt(sentences: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for index, sentence in enumerate(sentences):
        text = str(sentence["text"]).replace("\r\n", "\n").replace("\r", "\n").strip()
        blocks.append(f"{index + 1}\n{_srt_time(sentence['start'])} --> {_srt_time(sentence['end'])}\n{text}\n")
    return "\n".join(blocks)


def _render_output(fmt: str, sentences: list[dict[str, Any]], source: Path) -> str:
    if fmt == "json":
        payload = {
            "kind": "transcript",
            "version": 1,
            "source": abs_path(source),
            "duration": None,
            "sentences": sentences,
            "warnings": [],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if fmt == "srt":
        return _render_srt(sentences)
    return _build_ass(
        sentences,
        width=1280,
        height=720,
        font="Arial",
        font_size=48,
        color="&H00FFFFFF",
        outline=2.0,
        position="bottom",
    )


def subtitle_retime(
    source_value: str | Path,
    out_value: str | Path,
    *,
    offset: float | None = None,
    scale: float | None = None,
    map_value: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    out = Path(out_value)
    fmt = out.suffix.lower().lstrip(".")
    if fmt not in _OUT_FORMATS:
        raise SegError("USAGE_INVALID", f"--out 扩展名必须是 .srt/.ass/.json：{out.name}", hint="例如 --out out.srt")
    if map_value is None and offset is None and scale is None:
        raise SegError("USAGE_INVALID", "至少需要 --offset/--scale/--map 之一")
    if map_value is not None and (offset is not None or scale is not None):
        raise SegError("USAGE_INVALID", "--map 与 --offset/--scale 互斥，不能同时使用")
    points: list[tuple[float, float]] | None = None
    map_label: str | None = None
    offset_value: float | None = None
    scale_value: float | None = None
    if map_value is not None:
        points, map_label = _load_points(map_value)
        effective_offset, effective_scale = 0.0, 1.0
    else:
        offset_value = SUBTITLE_RETIME_OFFSET if offset is None else float(offset)
        if not math.isfinite(offset_value):
            raise SegError("USAGE_INVALID", f"--offset 必须是有限数：{offset}", details={"value": offset})
        scale_value = SUBTITLE_RETIME_SCALE if scale is None else float(scale)
        if not math.isfinite(scale_value) or scale_value <= 0:
            raise SegError("USAGE_INVALID", f"--scale 必须是大于 0 的有限数：{scale}", details={"value": scale})
        effective_offset, effective_scale = offset_value, scale_value
    source = check_input_file(source_value)
    payload, warnings = parse_subtitle_file(source)
    sentences = _retime_sentences(payload["sentences"], points=points, offset=effective_offset, scale=effective_scale)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    try:
        tmp.write_text(_render_output(fmt, sentences, source), encoding="utf-8")
        replace_temp(tmp, out)
    except OSError as exc:
        cleanup_temp(tmp)
        raise SegError(
            "INTERNAL_ERROR",
            f"写入字幕输出失败：{out}",
            hint="检查输出目录权限与磁盘空间",
            details={"path": abs_path(out), "error": str(exc)},
        ) from exc
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "output_format": fmt,
        "offset": offset_value,
        "scale": scale_value,
        "map": map_label,
        "sentence_count": len(sentences),
        "input_range": [payload["sentences"][0]["start"], payload["sentences"][-1]["end"]],
        "output_range": [sentences[0]["start"], sentences[-1]["end"]],
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("subtitle-retime", help="字幕按偏移/倍率/锚点重定时并转换格式")
    parser.add_argument("subtitle", help="输入字幕或 transcript（.srt/.ass/.json）")
    parser.add_argument("--out", required=True, help="输出路径（.srt/.ass/.json）")
    parser.add_argument("--offset", type=float, default=None, help="线性偏移秒数（可负；默认 0）")
    parser.add_argument("--scale", type=float, default=None, help="线性倍率（>0；默认 1）")
    parser.add_argument("--map", dest="map_value", default=None, help="分段线性锚点 JSON 路径（与 offset/scale 互斥）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return subtitle_retime(
        args.subtitle,
        args.out,
        offset=args.offset,
        scale=args.scale,
        map_value=args.map_value,
        force=args.force,
    )
