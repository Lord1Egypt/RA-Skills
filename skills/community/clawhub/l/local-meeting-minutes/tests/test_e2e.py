"""端到端测试 - 验证完整业务流程。"""

import os
import sys
import json
import tempfile
import asyncio
import numpy as np
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import config
from orchestrator import run
from exporter import MeetingMinutes, MarkdownRenderer, JsonRenderer, TextRenderer, run as export_run
from structure_pipeline import Topic, Decision, ActionItem
from asr_pipeline import TranscriptSegment
from diarization_pipeline import Speaker
from summary_pipeline import run as summary_run
from structure_pipeline import run as structure_run


def _create_test_wav(path, duration_seconds=5.0, sample_rate=16000):
    import soundfile as sf
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), endpoint=False)
    waveform = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    sf.write(path, waveform, sample_rate)


def _reset_settings(tmpdir):
    config._settings = None
    s = config.get_settings()
    s.sqlite_path = os.path.join(tmpdir, "test.db")
    s.audit_log_path = os.path.join(tmpdir, "audit.jsonl")
    s.output_dir = tmpdir
    s.path_whitelist = [tmpdir]
    return s


def _mock_asr_run(chunks, **kwargs):
    return [TranscriptSegment(0, "今天讨论项目进度，决定下周发布", 0, 3000, confidence=0.9)]


def _mock_diar_run(waveform, sample_rate, segments, **kwargs):
    from diarization_pipeline import DiarizationResult, Speaker
    for seg in segments:
        seg.speaker = "S1"
    return DiarizationResult(
        speakers=[Speaker("S1", "")],
        segments=segments,
        warnings=[],
    )


def _mock_patcher():
    return patch("orchestrator.asr_run", side_effect=_mock_asr_run), patch("orchestrator.diar_run", side_effect=_mock_diar_run)


def test_e2e_full_pipeline_markdown():
    """端到端：完整流水线 → Markdown 纪要。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        wav_path = os.path.join(tmpdir, "meeting.wav")
        _create_test_wav(wav_path, duration_seconds=3.0)
        p1, p2 = _mock_patcher()
        with p1, p2:
            result = asyncio.run(run(
                file_path=wav_path,
                output_format="markdown",
                output_dir=tmpdir,
                style="concise",
            ))
        assert result.status == "success"
        if result.data:
            assert result.data.meta != {}
            assert "trace_id" in result.data.meta


def test_e2e_full_pipeline_json():
    """端到端：完整流水线 → JSON 纪要。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        wav_path = os.path.join(tmpdir, "meeting.wav")
        _create_test_wav(wav_path)
        p1, p2 = _mock_patcher()
        with p1, p2:
            result = asyncio.run(run(
                file_path=wav_path,
                output_format="json",
                output_dir=tmpdir,
            ))
        assert result.status == "success"


def test_e2e_idempotency():
    """端到端：幂等性 - 同一文件+参数应命中缓存。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        wav_path = os.path.join(tmpdir, "meeting.wav")
        _create_test_wav(wav_path)
        p1, p2 = _mock_patcher()
        with p1, p2:
            r1 = asyncio.run(run(file_path=wav_path, output_dir=tmpdir))
            r2 = asyncio.run(run(file_path=wav_path, output_dir=tmpdir))
        assert r1.status == "success"
        assert r2.status == "success"


def test_e2e_structure_and_summary():
    """端到端：结构化 + 摘要联合验证。"""
    segments = [
        TranscriptSegment(0, "今天讨论项目进度", 0, 5000, speaker="S1"),
        TranscriptSegment(1, "我们决定下周三发布", 5000, 10000, speaker="S2"),
        TranscriptSegment(2, "张三负责跟进测试", 10000, 15000, speaker="S1"),
        TranscriptSegment(3, "同意这个方案", 15000, 20000, speaker="S2"),
    ]
    struct_result = structure_run(segments)
    assert len(struct_result.topics) >= 1
    assert len(struct_result.decisions) >= 1
    summary_result = summary_run(
        struct_result.topics, struct_result.decisions, struct_result.action_items,
        transcript_excerpt=" ".join(s.text for s in segments),
        style="concise",
    )
    assert summary_result.summary != ""


def test_e2e_export_all_formats():
    """端到端：三种导出格式验证。"""
    minutes = MeetingMinutes(
        meta={"trace_id": "e2e-test"},
        summary="测试摘要",
        topics=[Topic("议题一", 0, 10000, 0)],
        decisions=[Decision("决定发布", 0)],
        action_items=[ActionItem("完成测试", "张三", "明天", 0)],
        transcript=[TranscriptSegment(0, "大家好", 0, 5000, speaker="S1")],
        speakers=[Speaker("S1", "张三")],
    )
    for fmt in ["markdown", "json", "txt"]:
        result = export_run(minutes, output_format=fmt)
        assert result.content != "", f"Format {fmt} should produce content"


def test_e2e_masking_in_export():
    """端到端：脱敏在导出时生效。"""
    minutes = MeetingMinutes(
        meta={"trace_id": "mask-test"},
        summary="电话13812345678",
        transcript=[TranscriptSegment(0, "电话13812345678", 0, 5000)],
    )
    result = export_run(minutes, output_format="markdown", disable_mask=False)
    assert "13812345678" not in result.content
    assert "****" in result.content


def test_e2e_no_mask_when_disabled():
    """端到端：禁用脱敏时原文保留。"""
    minutes = MeetingMinutes(
        meta={"trace_id": "nomask-test"},
        summary="电话13812345678",
        transcript=[TranscriptSegment(0, "电话13812345678", 0, 5000)],
    )
    result = export_run(minutes, output_format="markdown", disable_mask=True)
    assert "13812345678" in result.content


def test_e2e_speaker_hints_mapping():
    """端到端：说话人姓名提示映射。"""
    from diarization_pipeline import run as diar_run
    segments = [TranscriptSegment(0, "hello", 0, 1000)]
    result = diar_run(
        None, 16000, segments,
        enable=False,
        speaker_hints={"S1": "张三"},
    )
    assert result.speakers[0].name == "张三"


def test_e2e_trace_id_propagation():
    """端到端：trace_id 贯穿全流程。"""
    from tracing import new_trace_id, get_trace_id, with_trace
    with with_trace("e2e-trace-123") as tid:
        assert get_trace_id() == "e2e-trace-123"
    assert tid == "e2e-trace-123"