"""内容结构化流水线 - 议题/决议/待办/指代消解/幻觉回溯。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from asr_pipeline import TranscriptSegment
from backend_selector import Backend, select


@dataclass
class SourceSpan:
    start_ms: int
    end_ms: int
    segment_id: int


@dataclass
class Topic:
    title: str
    start_ms: int
    end_ms: int
    index: int = 0


@dataclass
class Decision:
    text: str
    topic_index: int
    source_span: Optional[SourceSpan] = None
    status: str = "confirmed"


@dataclass
class ActionItem:
    text: str
    assignee: str = "待指派"
    deadline: str = ""
    topic_index: int = 0
    source_span: Optional[SourceSpan] = None
    status: str = "pending"


@dataclass
class StructureResult:
    topics: List[Topic] = field(default_factory=list)
    decisions: List[Decision] = field(default_factory=list)
    action_items: List[ActionItem] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


_DECISION_TRIGGERS = ["通过", "决定", "同意", "确认", "批准", "采纳", "敲定"]
_ACTION_TRIGGERS = ["需要", "负责", "跟进", "之前完成", "安排", "落实", "提交", "发送"]
_ASSIGNEE_RE = re.compile(r'([\u4e00-\u9fff]{2,4})\s*(?:来|去|负责|跟进|把|将)')
_DEADLINE_RE = re.compile(r'(\d{1,2}月\d{1,2}日|下周[一二三四五六日天]|本周[一二三四五六日天]|明天|后天|\d+号)')


def _find_source_span(text: str, segments: List[TranscriptSegment]) -> Optional[SourceSpan]:
    for seg in segments:
        if text[:10] in seg.text or seg.text[:10] in text:
            return SourceSpan(seg.start_ms, seg.end_ms, seg.segment_id)
    for seg in segments:
        words = [w for w in text if w in seg.text]
        if len(words) >= min(5, len(text) * 0.5):
            return SourceSpan(seg.start_ms, seg.end_ms, seg.segment_id)
    return None


def _split_topics(segments: List[TranscriptSegment], max_title: int = 20) -> List[Topic]:
    if not segments:
        return []
    topics: List[Topic] = []
    current_start = segments[0].start_ms
    current_title = segments[0].text[:max_title]
    for i, seg in enumerate(segments[1:], 1):
        gap = seg.start_ms - segments[i - 1].end_ms
        if gap > 10000:
            topics.append(Topic(current_title, current_start, segments[i - 1].end_ms, len(topics)))
            current_start = seg.start_ms
            current_title = seg.text[:max_title]
    topics.append(Topic(current_title, current_start, segments[-1].end_ms, len(topics)))
    return topics


def _extract_decisions(segments: List[TranscriptSegment], topics: List[Topic]) -> List[Decision]:
    decisions: List[Decision] = []
    for seg in segments:
        for trigger in _DECISION_TRIGGERS:
            if trigger in seg.text:
                idx = seg.text.find(trigger)
                end = min(idx + 40, len(seg.text))
                text = seg.text[idx:end].strip()
                topic_idx = 0
                for t in topics:
                    if t.start_ms <= seg.start_ms <= t.end_ms:
                        topic_idx = t.index
                        break
                span = _find_source_span(text, segments)
                if span:
                    decisions.append(Decision(text, topic_idx, span))
                else:
                    decisions.append(Decision(text, topic_idx, None, "pending_confirm"))
                break
    return decisions


def _extract_action_items(segments: List[TranscriptSegment], topics: List[Topic]) -> List[ActionItem]:
    items: List[ActionItem] = []
    for seg in segments:
        for trigger in _ACTION_TRIGGERS:
            if trigger in seg.text:
                idx = seg.text.find(trigger)
                end = min(idx + 40, len(seg.text))
                text = seg.text[idx:end].strip()
                assignee_match = _ASSIGNEE_RE.search(seg.text)
                assignee = assignee_match.group(1) if assignee_match else "待指派"
                deadline_match = _DEADLINE_RE.search(seg.text)
                deadline = deadline_match.group(1) if deadline_match else ""
                topic_idx = 0
                for t in topics:
                    if t.start_ms <= seg.start_ms <= t.end_ms:
                        topic_idx = t.index
                        break
                span = _find_source_span(text, segments)
                status = "pending" if span else "pending_confirm"
                items.append(ActionItem(text, assignee, deadline, topic_idx, span, status))
                break
    return items


def _resolve_coreference(decisions: List[Decision], items: List[ActionItem], segments: List[TranscriptSegment]) -> None:
    pronouns = {"他", "她", "这个", "那件事", "那个", "这项", "该"}
    for d in decisions:
        for p in pronouns:
            if p in d.text and d.status == "pending_confirm":
                d.text = d.text.replace(p, "[指代不明]")
    for item in items:
        for p in pronouns:
            if p in item.text and item.status == "pending_confirm":
                item.text = item.text.replace(p, "[指代不明]")


def _merge_fragments(topics: List[Topic], max_count: int = 20) -> List[Topic]:
    if len(topics) <= max_count:
        return topics
    step = len(topics) // max_count + 1
    merged: List[Topic] = []
    for i in range(0, len(topics), step):
        batch = topics[i:i + step]
        merged.append(Topic(
            batch[0].title, batch[0].start_ms, batch[-1].end_ms, len(merged)
        ))
    return merged


def run(
    segments: List[TranscriptSegment],
    context_attachments: Optional[List[str]] = None,
    backend: Optional[Backend] = None,
    max_title: int = 20,
) -> StructureResult:
    result = StructureResult()

    if not segments:
        result.warnings.append("ERR_EMPTY_TRANSCRIPT: No transcript segments")
        return result

    topics = _split_topics(segments, max_title)
    decisions = _extract_decisions(segments, topics)
    action_items = _extract_action_items(segments, topics)

    _resolve_coreference(decisions, action_items, segments)

    topics = _merge_fragments(topics)
    if len(topics) > 20:
        result.warnings.append(f"议题数量 {len(topics)} 较多，已合并")

    result.topics = topics
    result.decisions = decisions
    result.action_items = action_items
    return result