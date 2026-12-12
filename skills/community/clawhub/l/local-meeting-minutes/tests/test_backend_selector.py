"""backend_selector 模块单元测试。"""

import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from backend_selector import Backend, select, _DEVICE_PRIORITY, _QUANT_DEFAULT


def test_backend_defaults():
    b = Backend()
    assert b.device == "cpu"
    assert b.quantization == "int8"
    assert b.runtime == "torch"
    assert b.model_handle is None
    assert b.degraded is False
    assert b.warnings == []


def test_device_priority_order():
    assert _DEVICE_PRIORITY["npu"] < _DEVICE_PRIORITY["gpu"]
    assert _DEVICE_PRIORITY["gpu"] < _DEVICE_PRIORITY["cpu"]


def test_quant_default_mapping():
    assert _QUANT_DEFAULT["npu"] == "int8"
    assert _QUANT_DEFAULT["gpu"] == "fp16"
    assert _QUANT_DEFAULT["cpu"] == "int8"


def test_select_returns_backend():
    with patch("backend_selector._try_load_openvino", return_value=None), \
         patch("backend_selector._try_load_onnxruntime", return_value=None), \
         patch("backend_selector._try_load_torch", return_value=None):
        backend = select(model_path="", model_kind="nlp", device="auto")
    assert isinstance(backend, Backend)


def test_select_no_model_path():
    with patch("backend_selector._try_load_openvino", return_value=None), \
         patch("backend_selector._try_load_onnxruntime", return_value=None), \
         patch("backend_selector._try_load_torch", return_value=None):
        backend = select(model_path="", device="auto")
    assert backend.model_handle is None


def test_select_unavailable_device_fallback():
    with patch("backend_selector._try_load_openvino", return_value=None), \
         patch("backend_selector._try_load_onnxruntime", return_value=None), \
         patch("backend_selector._try_load_torch", return_value=None):
        backend = select(model_path="", device="npu")
    assert isinstance(backend, Backend)


def test_select_with_mock_model():
    mock_model = object()
    with patch("backend_selector._try_load_openvino", return_value=mock_model):
        backend = select(model_path="mock", model_kind="nlp", device="cpu")
    assert backend.model_handle is mock_model
    assert backend.runtime == "openvino"


def test_backend_degraded_flag():
    b = Backend(degraded=True, warnings=["test warning"])
    assert b.degraded
    assert len(b.warnings) == 1