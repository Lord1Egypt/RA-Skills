"""diarization_pipeline 模块单元测试。"""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from diarization_pipeline import (
    Speaker, DiarizationResult, run,
    _simple_energy_clustering, _merge_short_pauses, _filter_short_switches,
)
from asr_pipeline import TranscriptSegment


def test_speaker_defaults():
    s = Speaker("S1")
    assert s.label == "S1"
    assert s.name == ""


def test_diarization_result_defaults():
    r = DiarizationResult()
    assert r.speakers == []
    assert r.segments == []
    assert r.warnings == []


def test_simple_energy_clustering():
    waveform = np.random.randn(16000 * 10).astype(np.float32)
    segments = _simple_energy_clustering(waveform, 16000, 2)
    assert len(segments) > 0
    for seg in segments:
        assert "start_ms" in seg
        assert "end_ms" in seg
        assert "speaker" in seg
        assert seg["speaker"].startswith("S")


def test_merge_short_pauses_same_speaker():
    segments = [
        {"start_ms": 0, "end_ms": 3000, "speaker": "S1"},
        {"start_ms": 4000, "end_ms": 7000, "speaker": "S1"},
    ]
    merged = _merge_short_pauses(segments, 3000)
    assert len(merged) == 1
    assert merged[0]["end_ms"] == 7000


def test_merge_short_pauses_different_speaker():
    segments = [
        {"start_ms": 0, "end_ms": 3000, "speaker": "S1"},
        {"start_ms": 4000, "end_ms": 7000, "speaker": "S2"},
    ]
    merged = _merge_short_pauses(segments, 3000)
    assert len(merged) == 2


def test_filter_short_switches():
    segments = [
        {"start_ms": 0, "end_ms": 500, "speaker": "S1"},
        {"start_ms": 500, "end_ms": 5000, "speaker": "S2"},
    ]
    filtered = _filter_short_switches(segments, 1000)
    assert len(filtered) >= 1


def test_run_disabled():
    segments = [TranscriptSegment(0, "hello", 0, 1000)]
    result = run(None, 16000, segments, enable=False)
    assert len(result.warnings) > 0
    assert "未启用" in result.warnings[0]
    assert all(s.speaker == "S1" for s in result.segments)


def test_run_with_speaker_hints():
    segments = [TranscriptSegment(0, "hello", 0, 1000)]
    hints = {"S1": "张三"}
    result = run(None, 16000, segments, enable=False, speaker_hints=hints)
    assert result.speakers[0].name == "张三"


def test_run_empty_waveform():
    segments = [TranscriptSegment(0, "hello", 0, 1000)]
    result = run(np.array([]), 16000, segments, enable=True)
    assert len(result.warnings) > 0
    assert all(s.speaker == "S1" for s in result.segments)