"""摘要生成流水线 - 风格适配/长度/覆盖/幻觉校验。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from structure_pipeline import Decision, Topic, ActionItem


@dataclass
class SummaryResult:
    summary: str = ""
    warnings: List[str] = field(default_factory=list)


_STYLE_PROMPTS = {
    "concise": "请用简洁的短句要点概括会议内容，不展开细节",
    "detailed": "请详细概括会议内容，包含议题背景与决议理由",
    "bullet": "请用要点式（bullet points）概括会议内容",
}

_NUMBER_RE = re.compile(r'\d+')
_NAME_RE = re.compile(r'[\u4e00-\u9fff]{2,4}')
_DATE_RE = re.compile(r'\d{1,2}月\d{1,2}日|下周[一二三四五六日天]|明天|后天')


def _rule_based_summary(topics: List[Topic], decisions: List[Decision], style: str) -> str:
    parts: List[str] = []
    if style == "bullet":
        for t in topics:
            parts.append(f"- 议题：{t.title}")
        for d in decisions:
            parts.append(f"- 决议：{d.text}")
    else:
        parts.append("本次会议讨论了以下议题：" + "、".join(t.title for t in topics))
        if decisions:
            parts.append("达成决议：" + "；".join(d.text for d in decisions))
    return "\n".join(parts)


def _check_coverage(summary: str, topics: List[Topic], decisions: List[Decision]) -> List[str]:
    missing: List[str] = []
    for d in decisions:
        keywords = [w for w in d.text if len(w) > 1]
        if keywords and not any(k in summary for k in keywords[:3]):
            missing.append(d.text)
    return missing


def _check_hallucination(summary: str, transcript_text: str) -> str:
    numbers = set(_NUMBER_RE.findall(summary))
    transcript_numbers = set(_NUMBER_RE.findall(transcript_text))
    for n in numbers:
        if n not in transcript_numbers and len(n) > 1:
            summary = summary.replace(n, "[未核实]")
    return summary


def _compress_to_length(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n[已截断，完整内容见议题详情]"


def run(
    topics: List[Topic],
    decisions: List[Decision],
    action_items: List[ActionItem],
    transcript_excerpt: str = "",
    audio_duration_ms: int = 0,
    style: str = "concise",
    backend=None,
    model_path: str = "models/bart-large-cnn",
) -> SummaryResult:
    result = SummaryResult()

    if not topics:
        result.summary = "无会议内容"
        return result

    summary = _rule_based_summary(topics, decisions, style)
    result.warnings.append("规则式摘要")

    max_chars = max(50, int(audio_duration_ms / 60000 * 10))
    summary = _compress_to_length(summary, max_chars)

    missing = _check_coverage(summary, topics, decisions)
    if missing:
        summary += "\n\n关键决议：\n" + "\n".join(f"- {m}" for m in missing)

    if transcript_excerpt:
        summary = _check_hallucination(summary, transcript_excerpt)

    result.summary = summary
    return result