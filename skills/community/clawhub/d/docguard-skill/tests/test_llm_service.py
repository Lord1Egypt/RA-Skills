"""
LLMService candidate-resolution unit tests.

Verifies that every candidate model path carries its OWN device, so the
configured ``fallback.device`` (e.g. ``CPU``) is honored instead of silently
sharing the primary ``model.device`` (e.g. ``AUTO`` -> GPU,CPU).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server.config import Settings  # noqa: E402
from server.services.llm_service import LLMService  # noqa: E402


def _fake_settings(model_cfg: dict, tmp_path: Path) -> Settings:
    data = {
        "model": model_cfg,
        "providers": {
            "local": {"enabled": True, "python": ""},
            "cloud": {"enabled": False, "endpoint": "", "model": ""},
        },
        "security": {"local_only": True},
        "vectordb": {"path": str(tmp_path / "vectordb")},
    }
    return Settings(data, tmp_path / "model_config.yaml")


def _record_calls(monkeypatch, tmp_path: Path, model_cfg: dict):
    """Instantiate LLMService with all load backends stubbed to record calls."""
    settings = _fake_settings(model_cfg, tmp_path)
    calls: list = []

    def _fake_genai(self, model_dir: str, device: str | None = None) -> bool:
        calls.append(("genai", Path(model_dir).name, device))
        return False

    def _fake_ov(self, source, device=None) -> bool:
        calls.append(("ov", Path(str(source)).name, device))
        return False

    def _fake_hf(self, model_id: str) -> bool:
        calls.append(("hf", model_id, None))
        return False

    monkeypatch.setattr(LLMService, "_try_openvino_genai_subprocess", _fake_genai)
    monkeypatch.setattr(LLMService, "_try_openvino", _fake_ov)
    monkeypatch.setattr(LLMService, "_try_transformers", _fake_hf)
    return LLMService(settings), calls


@pytest.fixture
def model_dirs(tmp_path: Path):
    primary = tmp_path / "primary_ir"
    fallback = tmp_path / "fallback_ir"
    primary.mkdir()
    fallback.mkdir()
    return str(primary), str(fallback)


def test_fallback_cpu_respected_when_primary_is_auto(monkeypatch, tmp_path, model_dirs):
    """primary=AUTO, fallback.device=CPU -> fallback candidate MUST be CPU."""
    p, fb = model_dirs
    svc, calls = _record_calls(
        monkeypatch,
        tmp_path,
        {
            "auto_discover": False,
            "name": "primary",
            "path": p,
            "device": "AUTO",
            "fallback": {"name": "fb", "path": fb, "device": "CPU"},
        },
    )
    genai = [c for c in calls if c[0] == "genai"]
    assert len(genai) == 2, f"expected 2 genai attempts, got {calls}"
    # 主候选带 AUTO（其内部链 AUTO->GPU,CPU），fallback 候选必须只带 CPU
    assert genai[0][1:] == ("primary_ir", "AUTO")
    assert genai[1][1:] == ("fallback_ir", "CPU")
    assert svc.available is False  # all backends stubbed -> rule engine fallback


def test_fallback_inherits_primary_when_device_unspecified(monkeypatch, tmp_path, model_dirs):
    """fallback 未声明 device -> 跟随主设备 (AUTO)。"""
    p, fb = model_dirs
    svc, calls = _record_calls(
        monkeypatch,
        tmp_path,
        {
            "auto_discover": False,
            "name": "primary",
            "path": p,
            "device": "AUTO",
            "fallback": {"name": "fb", "path": fb},
        },
    )
    genai = [c for c in calls if c[0] == "genai"]
    assert len(genai) == 2, f"expected 2 genai attempts, got {calls}"
    assert genai[1][1:] == ("fallback_ir", "AUTO")


def test_each_candidate_uses_its_own_device_chain(monkeypatch, tmp_path, model_dirs):
    """primary=AUTO + fallback=GPU -> 各自携带独立 device；展开链互不干扰。"""
    p, fb = model_dirs
    svc, calls = _record_calls(
        monkeypatch,
        tmp_path,
        {
            "auto_discover": False,
            "name": "primary",
            "path": p,
            "device": "AUTO",
            "fallback": {"name": "fb", "path": fb, "device": "GPU"},
        },
    )
    genai = [c for c in calls if c[0] == "genai"]
    assert genai[0][2] == "AUTO"
    assert genai[1][2] == "GPU"
    # 展开链：AUTO -> (GPU, CPU)；GPU -> (GPU, CPU)；CPU -> (CPU,)
    assert LLMService._resolve_device_candidates("AUTO") == ("GPU", "CPU")
    assert LLMService._resolve_device_candidates("GPU") == ("GPU", "CPU")
    assert LLMService._resolve_device_candidates("CPU") == ("CPU",)
    assert LLMService._resolve_device_candidates("NPU") == ("NPU", "CPU")
