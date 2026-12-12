"""Optional OpenVINO executor for the included linear semantic model."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from device_probe import choose_openvino_device
from runtime_privacy import disable_openvino_telemetry


ROOT = Path(__file__).resolve().parents[1]


class LinearSemanticExecutor:
    def __init__(self, features: list[str], weights: list[float], bias: float, device_preference: str = "AUTO"):
        self.features = features
        self.weights = weights
        self.bias = float(bias)
        self.backend = "python-linear"
        self.openvino_installed = False
        self.available_devices: list[str] = []
        self.execution_devices: list[str] = []
        self.selection = choose_openvino_device(device_preference, [])
        self.error: str | None = None
        self.telemetry = disable_openvino_telemetry(ROOT)
        self._compiled = None
        self._np = None
        try:
            import numpy as np
            import openvino as ov

            core = ov.Core()
            self.openvino_installed = True
            self.available_devices = list(core.available_devices)
            self.selection = choose_openvino_device(device_preference, self.available_devices)
            input_node = ov.opset13.parameter([1, len(features)], ov.Type.f32, name="features")
            weight_node = ov.opset13.constant(np.asarray(weights, dtype=np.float32).reshape(len(features), 1))
            bias_node = ov.opset13.constant(np.asarray([[self.bias]], dtype=np.float32))
            logits = ov.opset13.add(ov.opset13.matmul(input_node, weight_node, False, False), bias_node)
            probability = ov.opset13.sigmoid(logits)
            model = ov.Model([probability], [input_node], "localshield-context-risk")
            self._compiled = core.compile_model(model, self.selection["compile_device"])
            try:
                self.execution_devices = [str(item) for item in self._compiled.get_property("EXECUTION_DEVICES")]
            except Exception:
                self.execution_devices = [self.selection["compile_device"]]
            self._np = np
            self.backend = "openvino-linear"
        except ImportError:
            self.error = "openvino_not_installed"
        except Exception as exc:
            self.error = f"openvino_compile_failed:{type(exc).__name__}"
            self.backend = "python-linear"
            self._compiled = None
            self._np = None

    def infer(self, active_features: set[str]) -> float:
        vector = [1.0 if feature in active_features else 0.0 for feature in self.features]
        if self._compiled is not None and self._np is not None:
            result = self._compiled([self._np.asarray([vector], dtype=self._np.float32)])
            return float(next(iter(result.values())).reshape(-1)[0])
        score = self.bias + sum(weight * value for weight, value in zip(self.weights, vector))
        return 1.0 / (1.0 + math.exp(-score))

    def info(self) -> dict[str, Any]:
        return {
            "backend": self.backend,
            "openvino_installed": self.openvino_installed,
            "available_devices": self.available_devices,
            "requested_device": self.selection["requested"],
            "compile_device": self.selection["compile_device"] if self.backend == "openvino-linear" else "CPU",
            "selected_device": "+".join(self.execution_devices) if self.backend == "openvino-linear" and self.execution_devices else "CPU",
            "execution_devices": self.execution_devices,
            "device_priority": self.selection["priority"],
            "device_fallback": self.selection["fallback"] or self.backend != "openvino-linear",
            "runtime_note": self.selection["reason"],
            "runtime_error": self.error,
            "telemetry": self.telemetry,
        }
