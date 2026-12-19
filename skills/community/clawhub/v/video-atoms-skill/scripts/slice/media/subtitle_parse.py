"""media.subtitle-parse：将 SRT / ASS / ASR JSON 规范化为 transcript.json。"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Any

from ..contracts import abs_path, check_input_file, load_json, round_time, success_envelope, write_json
from ..errors import SegError

_SRT_TIME_RE = re.compile(
    r"^\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})(?:\s+.*)?$"
)
_ASS_TIME_RE = re.compile(r"^\s*(\d+):(\d{2}):(\d{2})[.,](\d{1,3})\s*$")
_DEFAULT_ASS_FIELDS = [
    "Layer",
    "Start",
    "End",
    "Style",
    "Name",
    "MarginL",
    "MarginR",
    "MarginV",
    "Effect",
    "Text",
]


def _to_seconds(hours: str, minutes: str, seconds: str, fraction: str) -> float:
    frac_ms = int(fraction.ljust(3, "0")[:3])
    total = int(hours) * 3600 + int(minutes) * 60 + int(seconds) + frac_ms / 1000.0
    return round_time(total)


def _parse_srt_time(line: str, block_index: int) -> tuple[float, float]:
    match = _SRT_TIME_RE.match(line)
    if match is None:
        raise SegError(
            "INPUT_INVALID",
            f"SRT 时间行格式错误（块 {block_index + 1}）",
            hint="使用 HH:MM:SS,mmm --> HH:MM:SS,mmm",
            details={"block": block_index, "line": line},
        )
    return (
        _to_seconds(match.group(1), match.group(2), match.group(3), match.group(4)),
        _to_seconds(match.group(5), match.group(6), match.group(7), match.group(8)),
    )


def parse_srt_text(text: str) -> list[dict[str, Any]]:
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        raise SegError("INPUT_INVALID", "SRT 内容为空", hint="提供至少一条字幕")
    raw_items: list[dict[str, Any]] = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block_index, block in enumerate(blocks):
        lines = [line.strip() for line in block.split("\n")]
        if not any(lines):
            continue
        time_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_index is None:
            raise SegError(
                "INPUT_INVALID",
                f"SRT 块缺少时间行（块 {block_index + 1}）",
                details={"block": block_index},
            )
        start, end = _parse_srt_time(lines[time_index], block_index)
        body = "\n".join(lines[time_index + 1 :]).strip()
        if not body:
            raise SegError(
                "INPUT_INVALID",
                f"SRT 块文本为空（块 {block_index + 1}）",
                details={"block": block_index},
            )
        raw_items.append({"start": start, "end": end, "text": body})
    return raw_items


def _parse_ass_clock(value: str, index: int) -> float:
    match = _ASS_TIME_RE.match(value)
    if match is None:
        raise SegError(
            "INPUT_INVALID",
            f"ASS 时间格式错误（第 {index + 1} 条）",
            hint="使用 H:MM:SS.cc",
            details={"index": index, "value": value},
        )
    return _to_seconds(match.group(1), match.group(2), match.group(3), match.group(4))


def parse_ass_text(text: str) -> list[dict[str, Any]]:
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        raise SegError("INPUT_INVALID", "ASS 内容为空", hint="提供包含 [Events] 的 ASS 字幕")
    in_events = False
    fields: list[str] | None = None
    raw_items: list[dict[str, Any]] = []
    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if line.startswith("[") and line.endswith("]"):
            in_events = line.lower() == "[events]"
            continue
        if not in_events:
            continue
        if line.lower().startswith("format:"):
            fields = [part.strip() for part in line.split(":", 1)[1].split(",")]
            continue
        if not line.lower().startswith("dialogue:"):
            continue
        active_fields = fields or _DEFAULT_ASS_FIELDS
        lower_fields = [name.lower() for name in active_fields]
        if "start" not in lower_fields or "end" not in lower_fields or "text" not in lower_fields:
            raise SegError("INPUT_INVALID", "ASS Events Format 缺少 Start/End/Text 字段")
        payload = line.split(":", 1)[1].lstrip()
        parts = payload.split(",", len(active_fields) - 1)
        if len(parts) < len(active_fields):
            raise SegError(
                "INPUT_INVALID",
                f"ASS Dialogue 字段数量不足（第 {len(raw_items) + 1} 条）",
                details={"index": len(raw_items)},
            )
        index = len(raw_items)
        start_value = parts[lower_fields.index("start")].strip()
        end_value = parts[lower_fields.index("end")].strip()
        body = parts[lower_fields.index("text")].replace("\\N", "\n").replace("\\n", "\n").strip()
        if not body:
            raise SegError("INPUT_INVALID", f"ASS 字幕文本为空（第 {index + 1} 条）", details={"index": index})
        raw_items.append(
            {
                "start": _parse_ass_clock(start_value, index),
                "end": _parse_ass_clock(end_value, index),
                "text": body,
            }
        )
    if not raw_items:
        raise SegError("INPUT_INVALID", "ASS 中没有 Dialogue 字幕", hint="确认 [Events] 下存在 Dialogue 行")
    return raw_items


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    numeric = float(value)
    return numeric if math.isfinite(numeric) else None


def parse_asr_data(data: Any) -> tuple[list[dict[str, Any]], str | None, float | None]:
    source: str | None = None
    duration: float | None = None
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        if "utterances" in data:
            items = data["utterances"]
        elif "sentences" in data:
            items = data["sentences"]
        else:
            raise SegError("INPUT_INVALID", "ASR JSON 对象缺少 utterances/sentences 数组")
        raw_source = data.get("source")
        if isinstance(raw_source, str) and Path(raw_source).is_absolute():
            source = raw_source
        if "duration" in data and data["duration"] is not None:
            duration = _as_number(data["duration"])
            if duration is None or duration < 0:
                raise SegError("INPUT_INVALID", "ASR duration 必须是非负数字", details={"value": data["duration"]})
    else:
        raise SegError("INPUT_INVALID", "ASR JSON 必须是数组或对象")
    if not isinstance(items, list):
        raise SegError("INPUT_INVALID", "ASR 字幕项必须是数组")
    raw_items: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise SegError("INPUT_INVALID", f"ASR 第 {index + 1} 项必须是对象", details={"index": index})
        start = _as_number(item.get("start"))
        end = _as_number(item.get("end"))
        text = item.get("text")
        if start is None or end is None or not isinstance(text, str):
            raise SegError(
                "INPUT_INVALID",
                f"ASR 第 {index + 1} 项缺少合法 start/end/text",
                details={"index": index},
            )
        raw_items.append({"start": start, "end": end, "text": text})
    return raw_items, source, duration


def normalize_sentences(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not raw_items:
        raise SegError("INPUT_INVALID", "字幕内容为空", hint="至少提供一条字幕")
    sentences: list[dict[str, Any]] = []
    prev_start: float | None = None
    prev_end: float | None = None
    for index, item in enumerate(raw_items):
        start = _as_number(item.get("start"))
        end = _as_number(item.get("end"))
        text = item.get("text")
        if start is None or end is None or not isinstance(text, str):
            raise SegError("INPUT_INVALID", f"第 {index + 1} 条字幕字段无效", details={"index": index})
        if not text.strip():
            raise SegError("INPUT_INVALID", f"第 {index + 1} 条字幕文本为空", details={"index": index})
        start_r = round_time(start)
        end_r = round_time(end)
        if end_r <= start_r:
            raise SegError(
                "INPUT_INVALID",
                f"第 {index + 1} 条字幕 end <= start",
                hint="确保每条字幕 end > start",
                details={"index": index, "start": start_r, "end": end_r, "reason": "end<=start"},
            )
        if prev_start is not None and prev_end is not None:
            if start_r < prev_start - 1e-9:
                raise SegError(
                    "INPUT_INVALID",
                    f"第 {index + 1} 条字幕时间乱序",
                    hint="按 start 升序排列字幕",
                    details={"index": index, "reason": "乱序", "prev_start": prev_start, "start": start_r},
                )
            if start_r < prev_end - 1e-9:
                raise SegError(
                    "INPUT_INVALID",
                    f"第 {index + 1} 条字幕与上一条重叠",
                    hint="确保下一条 start >= 上一条 end",
                    details={"index": index, "reason": "重叠", "prev_end": prev_end, "start": start_r},
                )
        sentences.append({"index": index, "start": start_r, "end": end_r, "text": text.strip()})
        prev_start, prev_end = start_r, end_r
    return sentences


def parse_subtitle_file(source_value: str | Path) -> tuple[dict[str, Any], list[str]]:
    source = check_input_file(source_value)
    suffix = source.suffix.lower()
    warnings: list[str] = []
    source_field: str | None = None
    duration: float | None = None
    if suffix == ".srt":
        try:
            raw_items = parse_srt_text(source.read_text(encoding="utf-8-sig"))
        except UnicodeDecodeError as exc:
            raise SegError(
                "INPUT_INVALID",
                f"SRT 文件不是 UTF-8 文本：{source.name}",
                details={"error": str(exc)},
            ) from exc
    elif suffix == ".ass":
        try:
            raw_items = parse_ass_text(source.read_text(encoding="utf-8-sig"))
        except UnicodeDecodeError as exc:
            raise SegError(
                "INPUT_INVALID",
                f"ASS 文件不是 UTF-8 文本：{source.name}",
                details={"error": str(exc)},
            ) from exc
    elif suffix == ".json":
        raw_items, source_field, duration = parse_asr_data(load_json(source))
    else:
        raise SegError(
            "INPUT_INVALID",
            f"不支持的字幕输入格式：{source.suffix or '(无扩展名)'}",
            hint="输入使用 .srt、.ass 或 .json",
            details={"path": abs_path(source)},
        )
    sentences = normalize_sentences(raw_items)
    payload: dict[str, Any] = {
        "kind": "transcript",
        "version": 1,
        "source": source_field,
        "duration": round_time(duration) if duration is not None else None,
        "sentences": sentences,
        "warnings": warnings,
    }
    return payload, warnings


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("subtitle-parse", help="解析 SRT/ASS/ASR JSON 为 transcript.json")
    parser.add_argument("source", help="SRT、ASS 或 utterances.json 路径")
    parser.add_argument("--out", required=True, help="输出 transcript.json 路径")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    payload, warnings = parse_subtitle_file(args.source)
    out = Path(args.out)
    out_path = write_json(out, payload, force=False)
    total = round_time(sum(float(s["end"]) - float(s["start"]) for s in payload["sentences"]))
    return success_envelope(
        out=out_path,
        summary={"sentence_count": len(payload["sentences"]), "duration": total},
        warnings=warnings,
    )
