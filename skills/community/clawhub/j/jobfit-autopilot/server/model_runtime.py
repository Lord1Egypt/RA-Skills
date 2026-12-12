"""OpenVINO model lifecycle. It never computes or changes deterministic scores."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import threading
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INFO = json.loads((ROOT / "info.json").read_text(encoding="utf-8"))
MODEL = INFO["models"][0]
MODEL_DIR = ROOT / ".runtime" / "models" / MODEL["dir_name"]


def _clean_json(text: str, fallback: dict[str, Any]) -> dict[str, Any]:
    """Accept only the semantic fields; score-related model output is discarded."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return fallback
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError:
        return fallback
    expected = {"job_title", "responsibilities", "must_have", "nice_to_have", "core_skills", "education_requirement", "experience_requirement"}
    if not expected.issubset(parsed):
        return fallback
    output: dict[str, Any] = {}
    for key in expected:
        value = parsed[key]
        if key in {"responsibilities", "must_have", "nice_to_have", "core_skills"}:
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                return fallback
        elif not isinstance(value, str):
            return fallback
        output[key] = value
    return output


class LocalModelRuntime:
    def __init__(self, device: str | None = None) -> None:
        self.device = device or self._pick_device()
        self.pipeline: Any | None = None
        self.lock = threading.Lock()

    @staticmethod
    def _pick_device() -> str:
        try:
            import openvino as ov
            devices = ov.Core().available_devices
            return next((name for name in devices if name.startswith("GPU")), "CPU")
        except Exception:
            return "CPU"

    def ensure_model(self) -> Path:
        if all((MODEL_DIR / required).exists() for required in MODEL["required_files"]):
            return MODEL_DIR
        partial = MODEL_DIR.with_name(f"{MODEL_DIR.name}.partial")
        partial.mkdir(parents=True, exist_ok=True)
        from huggingface_hub import snapshot_download
        snapshot_download(repo_id=MODEL["model_id"], local_dir=str(partial), resume_download=True)
        missing = [file for file in MODEL["required_files"] if not (partial / file).exists()]
        if missing:
            raise RuntimeError(f"Model download incomplete: {missing}")
        if MODEL_DIR.exists():
            return MODEL_DIR
        os.replace(partial, MODEL_DIR)
        return MODEL_DIR

    def load(self) -> None:
        with self.lock:
            if self.pipeline is not None:
                return
            model_path = self.ensure_model()
            import openvino_genai as ov_genai
            self.pipeline = ov_genai.LLMPipeline(str(model_path), self.device)

    def generate(self, prompt: str, max_new_tokens: int = 300) -> str:
        self.load()
        assert self.pipeline is not None
        with self.lock:
            try:
                return str(self.pipeline.generate(prompt, max_new_tokens=max_new_tokens, temperature=0.1))
            except TypeError:
                return str(self.pipeline.generate(prompt, max_new_tokens=max_new_tokens))

    @staticmethod
    def _chat(system: str, user: str) -> str:
        return f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n"

    def semantic_parse(self, raw_job: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
        prompt = self._chat(
            "你是一个本地 JD 语义整理器。只输出合法 JSON，不输出 Markdown、分数或候选人建议。",
            "字段必须为 job_title,responsibilities,must_have,nice_to_have,core_skills,education_requirement,experience_requirement。只从 JD 原文提取事实；不确定时使用空字符串或空数组。\nJD:\n" + raw_job["jd_text"],
        )
        try:
            return _clean_json(self.generate(prompt, 420), fallback)
        except Exception:
            return fallback

    def explain(self, result: dict[str, Any]) -> str:
        candidate = result["candidate_match"]
        resume = result["resume_match"]
        advice = result["optimization_advice"][:4]
        prompt = self._chat(
            "你是本地求职分析解释器。禁止发明技能、经历、数字；不得改变分数；不得把基础说成熟练。",
            "仅依据下面已验证 JSON 写 3-5 句中文解释：\n" + json.dumps({"candidate": candidate, "resume": resume, "advice": advice}, ensure_ascii=False),
        )
        try:
            text = self.generate(prompt, 300).strip()
            return text if text else "本地模型未返回解释；请查看 evidence 化的优化建议。"
        except Exception:
            return "本地模型解释暂不可用；确定性评分与 evidence 化建议仍然有效。"


class MockModelRuntime:
    """Used only in tests; validates the localhost contract without downloading a model."""
    def semantic_parse(self, raw_job: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
        return fallback

    def explain(self, result: dict[str, Any]) -> str:
        return "Mock local explanation: deterministic scores and profile evidence remain authoritative."
