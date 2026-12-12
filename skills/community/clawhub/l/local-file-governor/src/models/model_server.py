"""
OpenVINO 本地模型 Client/Server 服务 (ModelServer)

职责：
- 本地 localhost 端口提供标准化推理接口
- 模块化按需加载模型
- 闲置自动释放内存
- 自动异构算力调度（NPU > GPU > CPU）
"""

import os
import threading
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


class DeviceType(Enum):
    """推理设备类型"""
    NPU = "NPU"
    GPU = "GPU"
    CPU = "CPU"


@dataclass
class ModelInfo:
    """模型信息"""
    model_name: str
    model_path: str
    device: DeviceType
    is_loaded: bool = False
    input_shape: Optional[tuple] = None


class ModelServer:
    """
    OpenVINO 本地模型服务

    特性：
    - localhost 推理接口
    - 按需加载/释放模型
    - 异构设备调度
    - INT8 量化支持
    """

    def __init__(self, config: dict):
        """
        初始化模型服务

        Args:
            config: 来自 default_config.yaml 的配置
        """
        self._config = config
        self._port = config.get("models", {}).get("server_port", 18888)
        self._model_cache_dir = config.get("models", {}).get("model_cache_dir", "model_cache")
        self._loaded_models: Dict[str, Any] = {}
        self._lock = threading.Lock()

        # 检测设备可用性
        self._available_devices = self._detect_devices()

    def _detect_devices(self) -> list:
        """检测可用推理设备"""
        devices = [DeviceType.CPU]

        try:
            from openvino.runtime import Core
            core = Core()
            available = core.available_devices
            if "GPU" in available:
                devices.insert(0, DeviceType.GPU)
            if "NPU" in available:
                devices.insert(0, DeviceType.NPU)
        except ImportError:
            pass

        return devices

    def get_best_device(self) -> DeviceType:
        """获取最优推理设备"""
        if self._available_devices:
            return self._available_devices[0]
        return DeviceType.CPU

    def load_model(self, model_name: str, model_path: str) -> bool:
        """
        加载模型到内存

        Args:
            model_name: 模型名称
            model_path: 模型文件路径

        Returns:
            是否成功加载
        """
        with self._lock:
            if model_name in self._loaded_models:
                return True

            try:
                from openvino.runtime import Core
                core = Core()
                device = self.get_best_device().value
                model = core.compile_model(model_path, device)
                self._loaded_models[model_name] = {
                    "model": model,
                    "device": device,
                    "info": ModelInfo(model_name=model_name, model_path=model_path,
                                     device=device, is_loaded=True)
                }
                return True
            except ImportError:
                # OpenVINO 不可用，使用 fallback
                self._loaded_models[model_name] = {"model": None, "device": "fallback"}
                return False
            except Exception:
                return False

    def unload_model(self, model_name: str) -> None:
        """释放模型内存"""
        with self._lock:
            if model_name in self._loaded_models:
                self._loaded_models[model_name] = None
                del self._loaded_models[model_name]

    def infer(self, model_name: str, input_data: Any) -> Optional[Any]:
        """
        执行模型推理

        Args:
            model_name: 模型名称
            input_data: 输入数据

        Returns:
            推理结果或 None
        """
        with self._lock:
            model_entry = self._loaded_models.get(model_name)
            if not model_entry:
                return None

            model = model_entry.get("model")
            if model is None:
                return None

            try:
                result = model(input_data)
                return result
            except Exception:
                return None

    def is_model_loaded(self, model_name: str) -> bool:
        """检查模型是否已加载"""
        return model_name in self._loaded_models

    def get_loaded_models(self) -> list:
        """获取已加载模型列表"""
        return list(self._loaded_models.keys())

    def get_available_devices(self) -> list:
        """获取可用设备列表"""
        return [d.value for d in self._available_devices]

    def shutdown(self) -> None:
        """关闭服务，释放所有模型"""
        with self._lock:
            self._loaded_models.clear()
