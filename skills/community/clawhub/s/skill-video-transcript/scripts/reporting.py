from __future__ import annotations

from pathlib import Path
from typing import Any

from common import ToolError, format_timestamp, read_json, require, write_json, write_text


def _metadata_from_capture(metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": metadata.get("title") or "",
        "author": metadata.get("author") or "",
        "source_url": metadata.get("source_url") or metadata.get("resolved_url") or "",
        "published_at": metadata.get("published_at") or "",
        "duration_seconds": metadata.get("duration_seconds") or 0,
        "source_language": "",
        "transcript_method": "faster-whisper ASR with one-second visual cross-check",
        "claim_disclaimer": "",
    }


def scaffold_report(video_dir: str | Path, config: dict[str, Any], force: bool = False) -> Path:
    video_path = Path(video_dir).expanduser().resolve()
    paths = config["paths"]
    metadata_path = video_path / paths["metadata_file"]
    transcript_path = video_path / paths["evidence_dir"] / paths["transcript_json"]
    report_path = video_path / paths["report_file"]
    if report_path.exists() and not force:
        raise ToolError(f"Report already exists; not overwriting: {report_path}")
    if not metadata_path.is_file():
        raise ToolError(f"Video metadata not found: {metadata_path}")
    if not transcript_path.is_file():
        raise ToolError(
            f"Transcript not found: {transcript_path}. Run the transcribe command first."
        )

    metadata = read_json(metadata_path)
    transcript = read_json(transcript_path)
    segments = transcript.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ToolError("The transcript contains no segments.")

    report = {
        "metadata": _metadata_from_capture(metadata),
        "segments": [
            {
                "id": index + 1,
                "start": float(segment["start"]),
                "end": float(segment["end"]),
                "speaker": "",
                "original": str(segment.get("text") or "").strip(),
                "chinese": "",
                "note": "",
            }
            for index, segment in enumerate(segments)
        ],
        "summary": {
            "one_line": "",
            "key_points": [],
            "sections": [],
            "quotes": [],
            "context_notes": [],
        },
    }
    report["metadata"]["source_language"] = transcript.get("language") or ""
    write_json(report_path, report)
    return report_path


def _merged_coverage(segments: list[dict[str, Any]]) -> float:
    intervals = sorted((float(item["start"]), float(item["end"])) for item in segments)
    total = 0.0
    current_start = None
    current_end = None
    for start, end in intervals:
        if current_start is None:
            current_start, current_end = start, end
            continue
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += current_end - current_start
            current_start, current_end = start, end
    if current_start is not None:
        total += current_end - current_start
    return max(0.0, total)


def _validate_report(report: dict[str, Any], config: dict[str, Any]) -> list[str]:
    if not isinstance(report, dict):
        raise ToolError("report.json must contain an object.")
    metadata = report.get("metadata")
    segments = report.get("segments")
    summary = report.get("summary")
    if not isinstance(metadata, dict) or not isinstance(segments, list) or not isinstance(summary, dict):
        raise ToolError("report.json needs metadata, segments, and summary objects.")
    if not str(metadata.get("title") or "").strip():
        raise ToolError("metadata.title cannot be empty.")
    if not segments:
        raise ToolError("segments cannot be empty.")

    warnings: list[str] = []
    previous_start = -1.0
    for index, segment in enumerate(segments, start=1):
        label = f"segment {index}"
        if not isinstance(segment, dict):
            raise ToolError(f"{label} is not an object.")
        for key in ("speaker", "original", "chinese"):
            if not str(segment.get(key) or "").strip():
                raise ToolError(f"{label}: '{key}' cannot be empty.")
        try:
            start = float(segment["start"])
            end = float(segment["end"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ToolError(f"{label}: invalid start/end time.") from exc
        if start < 0 or end <= start:
            raise ToolError(f"{label}: end time must be greater than start time.")
        if start < previous_start:
            raise ToolError(f"{label}: segments are not in chronological order.")
        previous_start = start

    duration = float(metadata.get("duration_seconds") or 0)
    if duration > 0:
        coverage = _merged_coverage(segments)
        ratio = coverage / duration
        warning_ratio = float(require(config["report"], "coverage_warning_ratio", "report"))
        if ratio < warning_ratio:
            warnings.append(
                f"Labelled speech covers {coverage:.1f}s of {duration:.1f}s "
                f"({ratio:.0%}); check that no audible section was omitted."
            )
        if float(segments[-1]["end"]) < duration - max(5.0, duration * 0.1):
            warnings.append(
                "The last labelled segment ends well before the media duration; "
                "check for omitted dialogue or music/credits."
            )
    return warnings


def _as_list(value: Any, label: str) -> list[Any]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ToolError(f"summary.{label} must be an array.")
    return value


def render_report(report_path: str | Path, config: dict[str, Any]) -> tuple[Path, Path]:
    path = Path(report_path).expanduser().resolve()
    if not path.is_file():
        raise ToolError(f"Report not found: {path}")
    report = read_json(path)
    warnings = _validate_report(report, config)
    metadata = report["metadata"]
    segments = report["segments"]
    summary = report["summary"]
    paths = config["paths"]

    title = str(metadata["title"]).strip()
    metadata_lines = []
    for key, label in (
        ("author", "发布者"),
        ("published_at", "发布时间"),
        ("source_language", "原语言"),
        ("transcript_method", "整理方式"),
    ):
        value = str(metadata.get(key) or "").strip()
        if value:
            metadata_lines.append(f"- **{label}：** {value}")
    source_url = str(metadata.get("source_url") or "").strip()
    if source_url:
        metadata_lines.append(f"- **原视频：** {source_url}")
    duration = float(metadata.get("duration_seconds") or 0)
    if duration:
        metadata_lines.append(f"- **时长：** {format_timestamp(duration)}")

    disclaimer = str(metadata.get("claim_disclaimer") or "").strip()
    transcript_parts = [
        f"# {title}｜完整分人逐字稿",
        "",
        *metadata_lines,
        "",
    ]
    if disclaimer:
        transcript_parts.extend([f"> {disclaimer}", ""])
    transcript_parts.extend(
        [
            "> 本文按原始发言顺序整理，保留口语重复与停顿；中文为逐句翻译，不是内容摘要。",
            "",
            "---",
            "",
            "## 逐字稿（按时间顺序）",
            "",
        ]
    )
    for segment in segments:
        speaker = str(segment["speaker"]).strip()
        original = str(segment["original"]).strip()
        chinese = str(segment["chinese"]).strip()
        note = str(segment.get("note") or "").strip()
        time_range = (
            f"{format_timestamp(segment['start'])}–{format_timestamp(segment['end'])}"
        )
        transcript_parts.extend(
            [
                f"**[{time_range}] {speaker}**",
                "",
                f"**原文：** {original}",
                "",
                f"**中文：** {chinese}",
                "",
            ]
        )
        if note:
            transcript_parts.extend([f"*校订说明：{note}*", ""])
    if warnings:
        transcript_parts.extend(["---", "", "## 校对提示", ""])
        transcript_parts.extend(f"- {warning}" for warning in warnings)
        transcript_parts.append("")

    summary_parts = [f"# {title}｜内容总结", ""]
    one_line = str(summary.get("one_line") or "").strip()
    if not one_line:
        raise ToolError("summary.one_line cannot be empty.")
    summary_parts.extend([f"**一句话概括：** {one_line}", ""])

    key_points = _as_list(summary.get("key_points"), "key_points")
    if key_points:
        summary_parts.extend(["## 核心观点", ""])
        for point in key_points:
            value = str(point).strip()
            if value:
                summary_parts.append(f"- {value}")
        summary_parts.append("")

    sections = _as_list(summary.get("sections"), "sections")
    for section in sections:
        if not isinstance(section, dict):
            raise ToolError("Each summary.sections item must be an object.")
        heading = str(section.get("heading") or "").strip()
        text = str(section.get("text") or "").strip()
        if not heading or not text:
            raise ToolError("Each summary section needs a heading and text.")
        summary_parts.extend([f"## {heading}", "", text, ""])

    quotes = _as_list(summary.get("quotes"), "quotes")
    if quotes:
        summary_parts.extend(["## 代表性原话", ""])
        for quote in quotes:
            if not isinstance(quote, dict):
                raise ToolError("Each summary.quotes item must be an object.")
            original = str(quote.get("original") or "").strip()
            chinese = str(quote.get("chinese") or "").strip()
            if not original or not chinese:
                raise ToolError("Each quote needs original and Chinese text.")
            summary_parts.extend([f"> {original}", ">", f"> {chinese}", ""])

    context_notes = _as_list(summary.get("context_notes"), "context_notes")
    if context_notes:
        summary_parts.extend(["## 背景与边界说明", ""])
        for note in context_notes:
            value = str(note).strip()
            if value:
                summary_parts.append(f"- {value}")
        summary_parts.append("")
    if disclaimer:
        summary_parts.extend(["## 真实性说明", "", disclaimer, ""])
    if warnings:
        summary_parts.extend(["## 校对提示", ""])
        summary_parts.extend(f"- {warning}" for warning in warnings)
        summary_parts.append("")

    transcript_path = path.parent / paths["transcript_markdown"]
    summary_path = path.parent / paths["summary_markdown"]
    write_text(transcript_path, "\n".join(transcript_parts).rstrip() + "\n")
    write_text(summary_path, "\n".join(summary_parts).rstrip() + "\n")
    return transcript_path, summary_path
