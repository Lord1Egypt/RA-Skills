"""audio_preprocess 模块单元测试。"""

import os
import sys
import tempfile
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from audio_preprocess import (
    AudioChunk, read_audio, resample, normalize_volume,
    split_by_silence, run,
)


def _create_wav(path, duration_seconds=2.0, sample_rate=16000):
    import soundfile as sf
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), endpoint=False)
    waveform = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    sf.write(path, waveform, sample_rate)


def test_audio_chunk_dataclass():
    chunk = AudioChunk(0, np.zeros(100), 16000, 0, 100)
    assert chunk.chunk_index == 0
    assert chunk.sample_rate == 16000
    assert chunk.start_ms == 0
    assert chunk.end_ms == 100
    assert chunk.overlap_with_previous_ms == 0.0


def test_resample_no_change():
    waveform = np.random.randn(1000).astype(np.float32)
    result = resample(waveform, 16000, 16000)
    assert np.allclose(result, waveform)


def test_resample_upsample():
    waveform = np.sin(np.linspace(0, 10, 100)).astype(np.float32)
    result = resample(waveform, 8000, 16000)
    assert len(result) > len(waveform)


def test_resample_downsample():
    waveform = np.sin(np.linspace(0, 10, 200)).astype(np.float32)
    result = resample(waveform, 16000, 8000)
    assert len(result) < len(waveform)


def test_normalize_volume():
    waveform = np.array([0.1, -0.2, 0.3, -0.4], dtype=np.float32)
    result = normalize_volume(waveform)
    peak = np.max(np.abs(result))
    target = 10 ** (-3.0 / 20.0)
    assert abs(peak - target) < 0.01


def test_normalize_volume_silence():
    waveform = np.zeros(100, dtype=np.float32)
    result = normalize_volume(waveform)
    assert np.allclose(result, waveform)


def test_split_by_silence_single_chunk():
    waveform = np.random.randn(16000 * 10).astype(np.float32)
    chunks = split_by_silence(waveform, 16000, max_chunk_seconds=30)
    assert len(chunks) == 1
    assert chunks[0][0] == 0
    assert chunks[0][2] == 0
    assert chunks[0][3] == 10000


def test_split_by_silence_multiple_chunks():
    waveform = np.random.randn(16000 * 70).astype(np.float32)
    chunks = split_by_silence(waveform, 16000, max_chunk_seconds=30, overlap_seconds=0.2)
    assert len(chunks) >= 2
    for i, (idx, chunk, start_ms, end_ms, overlap_ms) in enumerate(chunks):
        assert idx == i
        assert start_ms < end_ms
        if i > 0:
            assert overlap_ms > 0


def test_run_valid_wav():
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        _create_wav(path, duration_seconds=2.0)
        chunks = run(path, target_sr=16000, max_chunk_seconds=30)
        assert len(chunks) >= 1
        assert all(isinstance(c, AudioChunk) for c in chunks)
        assert all(c.sample_rate == 16000 for c in chunks)
    finally:
        os.unlink(path)


def test_run_duration_exceed():
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        _create_wav(path, duration_seconds=1.0)
        try:
            run(path, max_duration_minutes=0)
            assert False, "Should raise ERR_DURATION_EXCEED"
        except ValueError as e:
            assert "ERR_DURATION_EXCEED" in str(e)
    finally:
        os.unlink(path)


def test_run_silence_detection():
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        import soundfile as sf
        sf.write(path, np.zeros(16000, dtype=np.float32), 16000)
        try:
            run(path)
            assert False, "Should raise ERR_NO_VALID_SPEECH"
        except ValueError as e:
            assert "ERR_NO_VALID_SPEECH" in str(e)
    finally:
        os.unlink(path)