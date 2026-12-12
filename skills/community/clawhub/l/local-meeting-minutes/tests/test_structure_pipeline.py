"""structure_pipeline 模块单元测试。"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from structure_pipeline import (
    Topic, Decision, ActionItem, StructureResult, SourceSpan, run,
    _split_topics, _extract_decisions, _extract_action_items, _resolve_coreference,
)
from asr_pipeline import TranscriptSegment


def _make_segments():
    return [
        TranscriptSegment(0, "大家好，今天讨论项目进度", 0, 5000, speaker="S1"),
        TranscriptSegment(1, "我们决定下周三发布版本", 5000, 10000, speaker="S2"),
        TranscriptSegment(2, "张三负责跟进测试工作", 10000, 15000, speaker="S1"),
        TranscriptSegment(3, "同意这个方案", 15000, 20000, speaker="S2"),
    ]


def test_topic_defaults():
    t = Topic("测试议题", 0, 1000)
    assert t.index == 0


def test_decision_defaults():
    d = Decision("通过方案", 0)
    assert d.source_span is None
    assert d.status == "confirmed"


def test_action_item_defaults():
    a = ActionItem("完成任务")
    assert a.assignee == "待指派"
    assert a.deadline == ""
    assert a.topic_index == 0
    assert a.status == "pending"


def test_split_topics():
    segments = _make_segments()
    topics = _split_topics(segments, 20)
    assert len(topics) >= 1
    for t in topics:
        assert len(t.title) <= 20
        assert t.start_ms < t.end_ms


def test_split_topics_with_gap():
    segments = [
        TranscriptSegment(0, "议题一", 0, 5000),
        TranscriptSegment(1, "议题二", 20000, 25000),
    ]
    topics = _split_topics(segments, 20)
    assert len(topics) == 2


def test_extract_decisions():
    segments = _make_segments()
    topics = _split_topics(segments)
    decisions = _extract_decisions(segments, topics)
    assert len(decisions) >= 1
    for d in decisions:
        assert d.text != ""


def test_extract_decisions_with_triggers():
    segments = [
        TranscriptSegment(0, "我们决定采用方案A", 0, 5000),
        TranscriptSegment(1, "同意增加预算", 5000, 10000),
        TranscriptSegment(2, "确认下周发布", 10000, 15000),
    ]
    topics = _split_topics(segments)
    decisions = _extract_decisions(segments, topics)
    assert len(decisions) >= 2


def test_extract_action_items():
    segments = _make_segments()
    topics = _split_topics(segments)
    items = _extract_action_items(segments, topics)
    assert len(items) >= 1


def test_extract_action_items_with_assignee():
    segments = [
        TranscriptSegment(0, "张三负责写文档", 0, 5000),
        TranscriptSegment(1, "李四来跟进测试", 5000, 10000),
    ]
    topics = _split_topics(segments)
    items = _extract_action_items(segments, topics)
    assert len(items) >= 1


def test_resolve_coreference():
    decisions = [Decision("他负责这个", 0, status="pending_confirm")]
    items = [ActionItem("她去做那个", status="pending_confirm")]
    segments = _make_segments()
    _resolve_coreference(decisions, items, segments)
    assert "[指代不明]" in decisions[0].text or "他" in decisions[0].text
    assert "[指代不明]" in items[0].text or "她" in items[0].text


def test_run_empty_segments():
    result = run([])
    assert len(result.warnings) > 0
    assert "ERR_EMPTY_TRANSCRIPT" in result.warnings[0]


def test_run_valid_segments():
    segments = _make_segments()
    result = run(segments)
    assert len(result.topics) >= 1
    assert isinstance(result, StructureResult)


def test_run_topic_count_limit():
    segments = []
    for i in range(30):
        segments.append(TranscriptSegment(i, f"议题{i}", i * 20000, i * 20000 + 5000))
    result = run(segments, max_title=20)
    assert len(result.topics) <= 20