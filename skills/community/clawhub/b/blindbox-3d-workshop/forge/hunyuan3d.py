# -*- coding: utf-8 -*-
"""Hunyuan3D-2mini 本地 3D 生成引擎（腾讯开源，与云端混元3D API 同源）。

与云端版的关键差异：
1. 无需密钥、无按次计费、无 24 小时 URL 过期问题——GLB 直接落盘本地；
2. 云端按稀有度选用 3.0/3.1 + PBR + 面数；本地版映射为 DiT 步数 +
   八叉树分辨率 + 是否启用纹理管线（texgen），效果同构；
3. 设备自适应：有 CUDA 用 fp16，Intel AI PC 走 CPU/iGPU fp32
   （FlashVDM 加速在可用时自动开启）。

懒加载：server 常驻进程首次开盒时才加载权重，shape 管线先行，
纹理管线仅在抽到 SR 以上稀有度时加载（约 4GB，按需付内存）。
"""

from __future__ import annotations

import os
import threading
import traceback


class Hunyuan3DEngine:
    """对 hy3dgen（Hunyuan3D-2mini 官方包）的轻封装。"""

    def __init__(self, repo_dir: str, model_dir: str):
        self.repo_dir = repo_dir      # Hunyuan3D-2mini 代码仓库（含 hy3dgen 包）
        self.model_dir = model_dir    # 权重目录
        self._shape_pipe = None
        self._paint_pipe = None
        self._lock = threading.Lock()
        self.status = {"status": "idle", "error": ""}

    # ------------------------------------------------------------------
    def ensure_shape_loaded(self):
        if self._shape_pipe is not None:
            return
        with self._lock:
            if self._shape_pipe is not None:
                return
            self.status = {"status": "loading", "error": ""}
            try:
                if self.repo_dir not in os.sys.path:  # noqa: E501
                    os.sys.path.insert(0, self.repo_dir)
                from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline  # noqa: E502
                import torch  # noqa: F401

                use_cuda = torch.cuda.is_available()
                kwargs = {"torch_dtype": torch.float16 if use_cuda else torch.float32}
                try:
                    self._shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
                        self.model_dir, **kwargs)
                except Exception:
                    # 部分版本 from_pretrained 不接受 torch_dtype
                    self._shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
                        self.model_dir)
                if use_cuda:
                    self._shape_pipe.to("cuda")
                # FlashVDM 低显存/低内存加速（版本不支持时静默跳过）
                for fn in ("enable_flashvdm", "enable_flashvdm_on_cpu"):
                    if hasattr(self._shape_pipe, fn):
                        try:
                            getattr(self._shape_pipe, fn)()
                        except Exception:
                            pass
                self.status = {"status": "ready", "error": ""}
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                self.status = {"status": "degraded", "error": str(e)}
                raise

    def ensure_paint_loaded(self):
        if self._paint_pipe is not None:
            return
        with self._lock:
            if self._paint_pipe is not None:
                return
            from hy3dgen.texgen import Hunyuan3DPaintPipeline
            self._paint_pipe = Hunyuan3DPaintPipeline.from_pretrained(self.model_dir)

    # ------------------------------------------------------------------
    def generate(self, prompt: str | None = None, image: str | None = None,
                 steps: int = 30, octree_resolution: int = 256,
                 texture: bool = False, out_glb: str = "") -> str:
        """文生3D / 图生3D，导出 GLB，返回文件路径。"""
        self.ensure_shape_loaded()

        call_kwargs = {
            "num_inference_steps": steps,
            "octree_resolution": octree_resolution,
        }
        if image:
            mesh = self._shape_pipe(image=image, **call_kwargs)[0]
        else:
            # 2mini 支持文本条件；不同版本参数名存在 prompt/text 两种写法
            try:
                mesh = self._shape_pipe(prompt=prompt, **call_kwargs)[0]
            except (TypeError, ValueError):
                mesh = self._shape_pipe(text=prompt, **call_kwargs)[0]

        if texture:
            self.ensure_paint_loaded()
            mesh = self._paint_pipe(
                mesh, image=image) if image else self._paint_pipe(mesh)

        os.makedirs(os.path.dirname(out_glb), exist_ok=True)
        mesh.export(out_glb)
        return out_glb

    def state(self) -> dict:
        return {
            "status": self.status.get("status", "idle"),
            "shape_loaded": self._shape_pipe is not None,
            "paint_loaded": self._paint_pipe is not None,
            "model_dir": self.model_dir,
        }
