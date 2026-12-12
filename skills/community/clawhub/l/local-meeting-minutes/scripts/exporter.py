"""纪要导出器 - 脱敏/多格式/元信息/落盘。"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from asr_pipeline import TranscriptSegment
from diarization_pipeline import Speaker
from structure_pipeline import ActionItem, Decision, Topic
from summary_pipeline import SummaryResult


@dataclass
class MeetingMinutes:
    meta: Dict[str, Any] = field(default_factory=dict)
    summary: str = ""
    topics: List[Topic] = field(default_factory=list)
    decisions: List[Decision] = field(default_factory=list)
    action_items: List[ActionItem] = field(default_factory=list)
    transcript: List[TranscriptSegment] = field(default_factory=list)
    speakers: List[Speaker] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class ExportResult:
    content: str = ""
    path: str = ""
    warnings: List[str] = field(default_factory=list)


class Masker:
    _PATTERNS = [
        (re.compile(r'(1[3-9]\d{9})'), lambda m: m.group(1)[:3] + "****" + m.group(1)[-4:]),
        (re.compile(r'(\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx])'),
         lambda m: m.group(1)[:6] + "********" + m.group(1)[-4:]),
        (re.compile(r'(\d{16,19})'), lambda m: m.group(1)[:4] + "********" + m.group(1)[-4:]),
    ]

    def mask(self, text: str) -> str:
        for pattern, replacer in self._PATTERNS:
            text = pattern.sub(replacer, text)
        return text

    def mask_minutes(self, minutes: MeetingMinutes, disable: bool = False) -> MeetingMinutes:
        if disable:
            return minutes
        for seg in minutes.transcript:
            seg.text = self.mask(seg.text)
        for d in minutes.decisions:
            d.text = self.mask(d.text)
        for item in minutes.action_items:
            item.text = self.mask(item.text)
            if item.assignee:
                item.assignee = self.mask(item.assignee)
        minutes.summary = self.mask(minutes.summary)
        return minutes


class MetaBuilder:
    @staticmethod
    def build(
        audio_duration_ms: int,
        processing_time_ms: float,
        backend: str = "",
        model_version: str = "",
        trace_id: str = "",
        speakers: List[Speaker] = None,
        topics: List[Topic] = None,
        action_items: List[ActionItem] = None,
    ) -> Dict[str, Any]:
        return {
            "processing_time_ms": round(processing_time_ms, 2),
            "audio_duration_ms": audio_duration_ms,
            "speaker_count": len(speakers) if speakers else 0,
            "topic_count": len(topics) if topics else 0,
            "action_item_count": len(action_items) if action_items else 0,
            "model_version": model_version,
            "hardware_backend": backend,
            "trace_id": trace_id,
            "generated_at": datetime.now().isoformat(),
        }


class MarkdownRenderer:
    @staticmethod
    def render(m: MeetingMinutes) -> str:
        lines: List[str] = []
        if m.meta:
            lines.append("# 会议纪要")
            lines.append("")
            for k, v in m.meta.items():
                lines.append(f"- **{k}**: {v}")
            lines.append("")
        if m.summary:
            lines.append("## 摘要")
            lines.append(m.summary)
            lines.append("")
        for t in m.topics:
            lines.append(f"## 议题 {t.index + 1}：{t.title}")
            lines.append("")
        if m.decisions:
            lines.append("## 决议")
            for d in m.decisions:
                lines.append(f"- {d.text}")
            lines.append("")
        if m.action_items:
            lines.append("## 待办事项")
            for item in m.action_items:
                assignee = f"（{item.assignee}）" if item.assignee != "待指派" else ""
                deadline = f" 截止：{item.deadline}" if item.deadline else ""
                lines.append(f"- {item.text}{assignee}{deadline}")
            lines.append("")
        if m.transcript:
            lines.append("## 逐字稿")
            for seg in m.transcript:
                speaker = f"[{seg.speaker}] " if seg.speaker else ""
                lines.append(f"{speaker}{seg.text}")
            lines.append("")
        if m.warnings:
            lines.append("## 警告")
            for w in m.warnings:
                lines.append(f"- {w}")
        return "\n".join(lines)


class JsonRenderer:
    @staticmethod
    def render(m: MeetingMinutes) -> str:
        def default(o):
            if hasattr(o, "__dict__"):
                return o.__dict__
            return str(o)
        return json.dumps(m.__dict__, ensure_ascii=False, indent=2, default=default)


class TextRenderer:
    @staticmethod
    def render(m: MeetingMinutes) -> str:
        lines: List[str] = []
        if m.summary:
            lines.append(m.summary)
            lines.append("")
        for t in m.topics:
            lines.append(f"议题 {t.index + 1}：{t.title}")
        for d in m.decisions:
            lines.append(f"决议：{d.text}")
        for item in m.action_items:
            lines.append(f"待办：{item.text}（{item.assignee}）")
        for seg in m.transcript:
            lines.append(f"[{seg.speaker}] {seg.text}")
        return "\n".join(lines)


def run(
    minutes: MeetingMinutes,
    output_format: str = "markdown",
    output_dir: Optional[str] = None,
    disable_mask: bool = False,
) -> ExportResult:
    result = ExportResult()
    masker = Masker()
    minutes = masker.mask_minutes(minutes, disable_mask)

    if output_format in ("md", "markdown"):
        content = MarkdownRenderer.render(minutes)
        ext = ".md"
    elif output_format in ("json",):
        content = JsonRenderer.render(minutes)
        ext = ".json"
    else:
        content = TextRenderer.render(minutes)
        ext = ".txt"

    result.content = content

    if output_dir:
        try:
            os.makedirs(output_dir, exist_ok=True)
            filename = f"minutes_{minutes.meta.get('trace_id', 'output')}{ext}"
            filepath = os.path.join(output_dir, filename)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            result.path = os.path.abspath(filepath)
        except Exception as exc:
            result.warnings.append(f"输出目录不可写，已改为返回内容：{exc}")

    return result