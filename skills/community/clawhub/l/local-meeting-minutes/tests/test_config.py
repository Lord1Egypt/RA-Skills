"""config 模块单元测试。"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from config import Settings, get_settings


def test_settings_defaults():
    s = Settings()
    assert s.service_port == 8765
    assert s.cold_start_timeout == 60
    assert s.max_audio_minutes == 240
    assert s.chunk_seconds == 30.0
    assert s.chunk_overlap == 0.2
    assert s.target_sample_rate == 16000
    assert s.max_concurrent == 2
    assert s.confidence_threshold == 0.6
    assert s.speaker_min_switch == 1.0
    assert s.speaker_pause_merge == 3.0
    assert s.topic_max_title == 20
    assert s.summary_min_chars == 50
    assert s.audit_retention_days == 30
    assert s.graceful_shutdown_timeout == 30


def test_settings_model_paths():
    s = Settings()
    assert s.asr_model_path == "models/whisper-large-v3"
    assert s.diarization_model_path == "models/pyannote-3.1"
    assert s.nlp_model_path == "models/qwen2.5-7b-instruct"


def test_settings_backend_defaults():
    s = Settings()
    assert s.backend_preference == "auto"
    assert s.quantization_default == "auto"
    assert s.output_dir == "output"
    assert s.auth_token is None


def test_get_settings_singleton():
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_get_settings_env_override(monkeypatch):
    import config
    config._settings = None
    monkeypatch.setenv("SERVICE_PORT", "9999")
    monkeypatch.setenv("BACKEND_PREFERENCE", "npu")
    s = get_settings()
    assert s.service_port == 9999
    assert s.backend_preference == "npu"
    config._settings = None