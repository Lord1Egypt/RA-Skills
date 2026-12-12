"""异构推理后端选择器 - OpenVINO(NPU>GPU>CPU) → ONNXRuntime → PyTorch CPU。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Backend:
    device: str = "cpu"
    quantization: str = "int8"
    runtime: str = "torch"
    model_handle: object = None
    infer_fn: object = None
    degraded: bool = False
    warnings: List[str] = field(default_factory=list)


_DEVICE_PRIORITY = {"npu": 0, "gpu": 1, "cpu": 2}
_QUANT_DEFAULT = {"npu": "int8", "gpu": "fp16", "cpu": "int8"}


def _detect_openvino_devices() -> List[str]:
    try:
        try:
            from openvino.runtime import Core
        except ImportError:
            from openvino import Core
        core = Core()
        devices = core.available_devices
        return [d.lower() for d in devices]
    except Exception:
        return []


def _try_load_openvino(model_path: str, model_kind: str, device: str, quantization: str) -> Optional[object]:
    try:
        from optimum.intel import OVModelForSpeechSeq2Seq, OVModelForCTC, OVModelForMaskedLM
        loaders = {
            "asr_seq2seq": OVModelForSpeechSeq2Seq,
            "asr_ctc": OVModelForCTC,
            "nlp": OVModelForMaskedLM,
        }
        loader = loaders.get(model_kind, OVModelForMaskedLM)
        return loader.from_pretrained(model_path, export=True, device=device)
    except Exception:
        return None


def _try_load_onnxruntime(model_path: str) -> Optional[object]:
    try:
        import onnxruntime as ort
        return ort.InferenceSession(model_path)
    except Exception:
        return None


def _try_load_torch(model_path: str, model_kind: str) -> Optional[object]:
    try:
        from transformers import AutoModelForSpeechSeq2Seq, AutoModelForCTC, AutoModelForMaskedLM
        loaders = {
            "asr_seq2seq": AutoModelForSpeechSeq2Seq,
            "asr_ctc": AutoModelForCTC,
            "nlp": AutoModelForMaskedLM,
        }
        loader = loaders.get(model_kind, AutoModelForMaskedLM)
        return loader.from_pretrained(model_path)
    except Exception:
        return None


def select(
    model_path: str = "",
    model_kind: str = "nlp",
    device: str = "auto",
    quantization: str = "auto",
) -> Backend:
    backend = Backend()

    ov_devices = _detect_openvino_devices()
    if device == "auto":
        candidates = sorted(ov_devices, key=lambda d: _DEVICE_PRIORITY.get(d, 99))
        if not candidates:
            candidates = ["cpu"]
    else:
        if device not in ov_devices and device != "cpu":
            backend.warnings.append(f"ERR_BACKEND_UNAVAILABLE: {device} not available, available: {ov_devices}")
            candidates = ["cpu"]
        else:
            candidates = [device]

    for dev in candidates:
        quant = quantization if quantization != "auto" else _QUANT_DEFAULT.get(dev, "int8")
        handle = _try_load_openvino(model_path, model_kind, dev, quant)
        if handle is not None:
            backend.device = dev
            backend.quantization = quant
            backend.runtime = "openvino"
            backend.model_handle = handle
            return backend

    handle = _try_load_onnxruntime(model_path)
    if handle is not None:
        backend.runtime = "onnxruntime"
        backend.degraded = True
        backend.warnings.append("OpenVINO unavailable, fallback to ONNXRuntime")
        backend.model_handle = handle
        return backend

    handle = _try_load_torch(model_path, model_kind)
    if handle is not None:
        backend.runtime = "torch"
        backend.degraded = True
        backend.warnings.append("OpenVINO and ONNXRuntime unavailable, fallback to PyTorch CPU")
        backend.model_handle = handle
        return backend

    backend.warnings.append("ERR_BACKEND_UNAVAILABLE: No backend available")
    return backend