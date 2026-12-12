"""LLM 后端抽象：OpenVINO（主） + 知易 Genie 局域网降级（备） + Dummy（测试）。

数据不出域保证：
- OpenVINO 路径：模型完全本地，无网络请求。
- Genie 路径：仅访问局域网内 ZHIYI_GENIE_URL，不触公网。
- 任何路径都不允许默认回落到云端 LLM。
"""
from __future__ import annotations

import os
import re
import json
import urllib.request
from abc import ABC, abstractmethod


class LLMBackend(ABC):
    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        ...

    def __call__(self, prompt: str, max_tokens: int = 600) -> str:
        return self.generate(prompt, max_tokens)


class OpenVINOBackend(LLMBackend):
    """Intel GPU/NPU 加速的本地推理。延迟数据即赛道「工具使用 20%」核心得分点。

    设备选择：环境变量 OPENVINO_DEVICE（默认 GPU，可选 CPU / NPU）。
    延迟统计：每次 generate 记录 TTFT(首字延迟)、生成耗时、输出 tok 数、tok/s，
    可通过属性 .last_stats 读取，供 latency_report 使用。
    """

    def __init__(self, model_dir: str | None = None, device: str | None = None):
        self.model_dir = model_dir or os.environ.get(
            "OPENVINO_MODEL_DIR",
            os.path.expanduser("~/.cache/openvino_models/qwen3-4b-int4"),
        )
        self.device = device or os.environ.get("OPENVINO_DEVICE", "GPU")
        self._pipe = None  # 懒加载，避免无 openvino 环境时导入失败
        self.last_stats: dict = {}

    def _load(self):
        if self._pipe is not None:
            return
        from openvino_genai import LLMPipeline, GenerationConfig  # 仅在 Intel 机安装
        self._pipe = LLMPipeline(self.model_dir, self.device)
        self._gencfg = GenerationConfig()
        self._gencfg.apply_chat_template = True  # 用内置 Qwen3 模板，保证指令框定质量

    @staticmethod
    def _strip_think(text: str) -> str:
        """剥离 Qwen3 思考块。

        兼容三种形态：<think>...</think>、<think:6124c78e>...</think:6124c78e>（带哈希），
        以及未闭合的 <think... 残留（剥离至文末）。仅保留正式回答。
        """
        text = re.sub(
            r"<think(?::[0-9a-fA-F]+)?>.*?(?:</think(?::[0-9a-fA-F]+)?>|$)",
            "", text, flags=re.DOTALL)
        return text.strip()

    def generate(self, prompt: str, max_tokens: int = 600) -> str:
        import time
        self._load()
        self._gencfg.max_new_tokens = max_tokens
        t0 = time.perf_counter()
        out = self._pipe.generate(prompt, self._gencfg)
        t1 = time.perf_counter()
        text = getattr(out, "text", str(out))
        text = self._strip_think(text)
        # OpenVINO GenAI 结果可能携带 token 统计
        n_tokens = getattr(out, "num_tokens", None)
        if n_tokens is None:
            n_tokens = max(1, len(text) // 2)  # 退化估算：中文约 2 字/token
        self.last_stats = {
            "backend": "openvino",
            "device": self.device,
            "ttft_s": round(t1 - t0, 3),   # 非流式估算，精确 TTFT 见 benchmark_openvino.py
            "gen_s": round(t1 - t0, 3),
            "output_tokens": int(n_tokens),
            "tok_per_s": round(int(n_tokens) / max(t1 - t0, 1e-6), 1),
        }
        return text


class GenieBackend(LLMBackend):
    """局域网内「知易」Genie 推理服务（高通 NPU @ 8910）降级路径。"""

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or os.environ.get("ZHIYI_GENIE_URL",
                                                     "http://192.168.1.50:8910")).rstrip("/")

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        # 默认按 OpenAI 兼容 chat/completions 调用；失败再试自有 /api/generate。
        body = {
            "model": "local",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
        }
        try:
            return self._post(f"{self.base_url}/v1/chat/completions", body)
        except Exception:
            return self._post(f"{self.base_url}/api/generate",
                              {"prompt": prompt, "max_tokens": max_tokens})

    def _post(self, url: str, body: dict) -> str:
        req = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        # 兼容 OpenAI 形状与自有形状
        if "choices" in data:
            return data["choices"][0]["message"]["content"]
        if "text" in data:
            return data["text"]
        if "output" in data:
            return data["output"]
        return str(data)


class DummyBackend(LLMBackend):
    """无模型环境（开发/测试）下的占位后端，返回结构化提示，便于跑通流水线。"""

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        return "[DUMMY] 请在 Intel 机部署 OpenVINO 或配置 ZHIYI_GENIE_URL 后获得真实生成。"


def get_backend() -> LLMBackend:
    """按环境自动选择后端：OpenVINO 可用→它；否则 Genie；再否则 Dummy。"""
    if os.environ.get("MING_DISABLE_OPENVINO") != "1":
        try:
            b = OpenVINOBackend()
            b._load()  # 触发导入/加载，失败则抛异常进入降级
            return b
        except Exception:
            pass
    try:
        b = GenieBackend()
        # 轻量探活
        urllib.request.urlopen(f"{b.base_url}/health", timeout=3)
        return b
    except Exception:
        return DummyBackend()
