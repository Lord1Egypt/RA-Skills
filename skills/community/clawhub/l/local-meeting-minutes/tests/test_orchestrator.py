"""orchestrator 集成测试 - 验证全流水线串联。"""

import os
import sys
import tempfile
import asyncio
import numpy as np
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import config
from orchestrator import run, MeetingMinutesResponse
from asr_pipeline import TranscriptSegment


def _create_test_wav(path, duration_seconds=3.0, sample_rate=16000):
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
    return [TranscriptSegment(0, "测试转写内容", 0, 1000, confidence=0.9)]


def _mock_diar_run(waveform, sample_rate, segments, **kwargs):
    from diarization_pipeline import DiarizationResult, Speaker
    for seg in segments:
        seg.speaker = "S1"
    return DiarizationResult(
        speakers=[Speaker("S1", kwargs.get("speaker_hints", {}).get("S1", "") if kwargs.get("speaker_hints") else "")],
        segments=segments,
        warnings=[],
    )


def _mock_patcher():
    return patch("orchestrator.asr_run", side_effect=_mock_asr_run), patch("orchestrator.diar_run", side_effect=_mock_diar_run)


def test_orchestrator_response_defaults():
    r = MeetingMinutesResponse()
    assert r.status == "success"
    assert r.task_id == ""
    assert r.data is None
    assert r.error_code == ""
    assert r.warnings == []


def test_orchestrator_file_not_found():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        result = asyncio.run(run(file_path="/nonexistent/file.wav"))
        assert result.status == "error"
        assert result.error_code in ("ERR_FILE_NOT_FOUND", "ERR_PATH_FORBIDDEN")


def test_orchestrator_path_forbidden():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        wav_path = os.path.join(tmpdir, "test.wav")
        _create_test_wav(wav_path)
        config.get_settings().path_whitelist = ["/some/other/dir"]
        result = asyncio.run(run(file_path=wav_path))
        assert result.status == "error"
        assert result.error_code == "ERR_PATH_FORBIDDEN"


def test_orchestrator_unsupported_format():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        bad_path = os.path.join(tmpdir, "test.txt")
        with open(bad_path, "w") as f:
            f.write("not audio")
        result = asyncio.run(run(file_path=bad_path))
        assert result.status == "error"
        assert result.error_code == "ERR_FORMAT_UNSUPPORTED"


def test_orchestrator_valid_wav():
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
            ))
        assert result.status == "success"
        assert result.task_id != ""
        assert result.data is not None or result.meta.get("cached")


def test_orchestrator_json_output():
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


def test_orchestrator_no_diarization():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        wav_path = os.path.join(tmpdir, "meeting.wav")
        _create_test_wav(wav_path)
        p1, p2 = _mock_patcher()
        with p1, p2:
            result = asyncio.run(run(
                file_path=wav_path,
                enable_diarization=False,
                output_dir=tmpdir,
            ))
        assert result.status == "success"


def test_orchestrator_with_speaker_hints():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        wav_path = os.path.join(tmpdir, "meeting.wav")
        _create_test_wav(wav_path)
        p1, p2 = _mock_patcher()
        with p1, p2:
            result = asyncio.run(run(
                file_path=wav_path,
                enable_diarization=False,
                speaker_hints={"S1": "张三"},
                output_dir=tmpdir,
            ))
        assert result.status == "success"