"""asr_pipeline 模块单元测试。"""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from asr_pipeline import TranscriptSegment, run, _detect_lang, _dedup_overlap
from audio_preprocess import AudioChunk


def test_transcript_segment_defaults():
    seg = TranscriptSegment(segment_id=0, text="hello", start_ms=0, end_ms=1000)
    assert seg.confidence == 1.0
    assert seg.review is False
    assert seg.lang == "zh"
    assert seg.speaker == ""


def test_detect_lang_chinese():
    assert _detect_lang("你好世界") == "zh"


def test_detect_lang_english():
    assert _detect_lang("hello world") == "en"


def test_detect_lang_mixed():
    assert _detect_lang("你好 hello") == "mixed"


def test_dedup_overlap_single():
    segs = [TranscriptSegment(0, "hello", 0, 1000)]
    result = _dedup_overlap(segs)
    assert len(result) == 1


def test_dedup_overlap_removes_duplicate():
    segs = [
        TranscriptSegment(0, "hello world test", 0, 1000),
        TranscriptSegment(1, "hello world", 800, 1500),
    ]
    result = _dedup_overlap(segs)
    assert len(result) == 1


def test_dedup_overlap_keeps_different():
    segs = [
        TranscriptSegment(0, "hello world", 0, 1000),
        TranscriptSegment(1, "foo bar", 1000, 2000),
    ]
    result = _dedup_overlap(segs)
    assert len(result) == 2


def test_run_empty_chunks():
    result = run([])
    assert result == []


def test_run_with_mock_chunks():
    from backend_selector import Backend
    waveform = np.zeros(16000, dtype=np.float32)
    chunks = [AudioChunk(0, waveform, 16000, 0, 1000)]
    backend = Backend(model_handle=object())
    result = run(chunks, backend=backend, model_path="nonexistent-model")
    assert isinstance(result, list)