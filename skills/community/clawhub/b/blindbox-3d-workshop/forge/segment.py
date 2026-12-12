# -*- coding: utf-8 -*-
"""U2Netp × OpenVINO 主体分割引擎（草图/图片模式预处理）。

替代云端版 tencentcloud-yt-segment-portrait Skill：
用户上传的手绘草图质量参差不齐——手机拍的、光线偏暗的、背景杂乱的。
先用 U2Netp 把草图主体从背景中分离，生成透明背景 PNG 再喂给图生3D，
生成稳定性和模型质量提升明显。

U2Netp 仅 4.7MB，纯 CNN 结构，OpenVINO CPU 上毫秒级完成，
是"小模型办大事"的典型：与本 Skill 另两个模型形成异构分工。
"""

from __future__ import annotations

import os
import threading
import traceback

import numpy as np


class U2NetSegmenter:

    INPUT_SIZE = 320

    def __init__(self, model_path: str):
        self.model_path = model_path
        self._compiled = None
        self._device = ""
        self._lock = threading.Lock()
        self.status = {"status": "idle", "error": ""}

    def ensure_loaded(self):
        if self._compiled is not None:
            return
        with self._lock:
            if self._compiled is not None:
                return
            self.status = {"status": "loading", "error": ""}
            try:
                import openvino as ov
                from PIL import Image

                if not os.path.isfile(self.model_path):
                    raise FileNotFoundError(
                        f"u2netp.onnx 未找到: {self.model_path}，请先执行 setup_models.py")

                core = ov.Core()
                model = core.read_model(self.model_path)
                device = None
                for dev in ("GPU", "CPU"):  # 小模型 CPU 足够，iGPU 优先纯属顺手
                    try:
                        self._compiled = core.compile_model(model, dev)
                        device = dev
                        break
                    except Exception:
                        continue
                self._device = device
                self.status = {"status": "ready", "error": ""}
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                self.status = {"status": "degraded", "error": str(e)}
                raise

    def _preprocess(self, img) -> np.ndarray:
        img = img.convert("RGB").resize(
            (self.INPUT_SIZE, self.INPUT_SIZE), __import__("PIL.Image", fromlist=["Image"]).LANCZOS)
        x = np.asarray(img, dtype=np.float32) / 255.0
        x = (x - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / \
            np.array([0.229, 0.224, 0.225], dtype=np.float32)
        return x.transpose(2, 0, 1)[None, ...]  # HWC -> NCHW

    def remove_background(self, image_path: str, out_png: str) -> str:
        """抠图：输入图片，输出透明背景 PNG（alpha 由显著性图生成）。"""
        self.ensure_loaded()
        from PIL import Image

        img = Image.open(image_path)
        x = self._preprocess(img)

        input_name = self._compiled.input(0).get_any_name()
        result = self._compiled({input_name: x})
        salience = np.asarray(next(iter(result.values())))[0][0]  # (320, 320)
        salience = (salience - salience.min()) / (salience.ptp() + 1e-8)

        # 显著性图放大回原尺寸 -> alpha 通道（软边缘，阈值截断低置信背景）
        alpha = Image.fromarray((salience * 255).astype(np.uint8)).resize(img.size)
        alpha_np = np.asarray(alpha, dtype=np.float32)
        alpha_np = np.clip((alpha_np - 40.0) * (255.0 / 175.0), 0, 255).astype(np.uint8)

        rgba = np.asarray(img.convert("RGBA"), dtype=np.uint8).copy()
        rgba[..., 3] = alpha_np
        os.makedirs(os.path.dirname(out_png), exist_ok=True)
        Image.fromarray(rgba, mode="RGBA").save(out_png)
        return out_png

    def state(self) -> dict:
        return {
            "status": self.status.get("status", "idle"),
            "device": self._device,
            "model_path": self.model_path,
        }
