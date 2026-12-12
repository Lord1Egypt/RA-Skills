"""exporter 模块单元测试。"""

import os
import sys
import json
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from exporter import (
    MeetingMinutes, ExportResult, Masker, MetaBuilder,
    MarkdownRenderer, JsonRenderer, TextRenderer, run,
)
from asr_pipeline import TranscriptSegment
from diarization_pipeline import Speaker
from structure_pipeline import Topic, Decision, ActionItem


def _make_minutes():
    return MeetingMinutes(
        meta={"trace_id": "test123", "processing_time_ms": 100.0},
        summary="测试摘要",
        topics=[Topic("议题一", 0, 10000, 0)],
        decisions=[Decision("决定发布", 0)],
        action_items=[ActionItem("完成测试", "张三", "明天", 0)],
        transcript=[TranscriptSegment(0, "大家好", 0, 5000, speaker="S1")],
        speakers=[Speaker("S1", "张三")],
    )


def test_masker_phone_number():
    masker = Masker()
    result = masker.mask("电话13812345678")
    assert "13812345678" not in result
    assert "****" in result


def test_masker_id_card():
    masker = Masker()
    result = masker.mask("身份证110101199001011234")
    assert "110101199001011234" not in result


def test_masker_normal_text():
    masker = Masker()
    result = masker.mask("普通文本没有敏感信息")
    assert result == "普通文本没有敏感信息"


def test_masker_mask_minutes():
    minutes = _make_minutes()
    masker = Masker()
    result = masker.mask_minutes(minutes)
    assert isinstance(result, MeetingMinutes)


def test_masker_disable():
    minutes = _make_minutes()
    masker = Masker()
    original_summary = minutes.summary
    result = masker.mask_minutes(minutes, disable=True)
    assert result.summary == original_summary


def test_meta_builder():
    meta = MetaBuilder.build(
        audio_duration_ms=60000,
        processing_time_ms=500.0,
        backend="npu",
        trace_id="test123",
        speakers=[Speaker("S1")],
        topics=[Topic("t", 0, 100)],
        action_items=[ActionItem("a")],
    )
    assert meta["audio_duration_ms"] == 60000
    assert meta["speaker_count"] == 1
    assert meta["topic_count"] == 1
    assert meta["action_item_count"] == 1
    assert meta["trace_id"] == "test123"


def test_markdown_renderer():
    minutes = _make_minutes()
    content = MarkdownRenderer.render(minutes)
    assert "# 会议纪要" in content
    assert "## 摘要" in content
    assert "测试摘要" in content


def test_json_renderer():
    minutes = _make_minutes()
    content = JsonRenderer.render(minutes)
    data = json.loads(content)
    assert "meta" in data
    assert "summary" in data


def test_text_renderer():
    minutes = _make_minutes()
    content = TextRenderer.render(minutes)
    assert "测试摘要" in content
    assert "议题" in content


def test_run_markdown():
    minutes = _make_minutes()
    result = run(minutes, output_format="markdown")
    assert result.content != ""
    assert "# 会议纪要" in result.content


def test_run_json():
    minutes = _make_minutes()
    result = run(minutes, output_format="json")
    assert result.content != ""
    json.loads(result.content)


def test_run_text():
    minutes = _make_minutes()
    result = run(minutes, output_format="txt")
    assert result.content != ""


def test_run_with_output_dir():
    minutes = _make_minutes()
    with tempfile.TemporaryDirectory() as tmpdir:
        result = run(minutes, output_format="markdown", output_dir=tmpdir)
        assert result.path != ""
        assert os.path.exists(result.path)


def test_run_disable_mask():
    minutes = _make_minutes()
    result = run(minutes, output_format="markdown", disable_mask=True)
    assert "测试摘要" in result.content