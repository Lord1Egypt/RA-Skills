"""配置外置模块 - 基于 pydantic-settings 加载配置。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Settings:
    service_port: int = 8765
    cold_start_timeout: int = 60
    max_audio_minutes: int = 240
    chunk_seconds: float = 30.0
    chunk_overlap: float = 0.2
    target_sample_rate: int = 16000
    max_concurrent: int = 2
    confidence_threshold: float = 0.6
    speaker_min_switch: float = 1.0
    speaker_pause_merge: float = 3.0
    topic_max_title: int = 20
    summary_min_chars: int = 50
    audit_retention_days: int = 30
    graceful_shutdown_timeout: int = 30

    asr_model_path: str = "models/whisper-large-v3"
    diarization_model_path: str = "models/pyannote-3.1"
    nlp_model_path: str = "models/qwen2.5-7b-instruct"
    summary_model_path: str = "models/bart-large-cnn"

    backend_preference: str = "auto"
    quantization_default: str = "auto"
    output_dir: str = "output"
    sensitive_dict_path: str = "references/sensitive_words.txt"
    path_whitelist: List[str] = field(default_factory=lambda: ["."])
    auth_token: Optional[str] = None

    sqlite_path: str = "data/task_store.db"
    audit_log_path: str = "data/audit.jsonl"


_settings: Optional[Settings] = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        port = os.environ.get("SERVICE_PORT")
        if port:
            _settings.service_port = int(port)
        backend = os.environ.get("BACKEND_PREFERENCE")
        if backend:
            _settings.backend_preference = backend
    return _settings