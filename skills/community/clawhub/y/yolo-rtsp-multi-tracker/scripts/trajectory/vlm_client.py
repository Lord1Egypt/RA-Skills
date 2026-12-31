"""VLM 调用客户端：把 settings.json → vlm 配置变成 VLMAnnotator 需要的 call_fn。

约定
----
VLMAnnotator 依赖 `call_fn(prompt: str, image_bytes: bytes) -> str`。
本模块实现一个 **OpenAI 兼容** 的视觉 chat 调用（绝大多数国内外大模型服务都
兼容此协议），只依赖 requests（已在 requirements.txt）。

配置（settings.json → vlm）
---------------------------
```json
"vlm": {
  "enabled": false,
  "endpoint": "https://<你的服务>/v1/chat/completions",
  "model": "<模型名>",
  "api_key_env": "VLM_API_KEY",
  "timeout_sec": 60
}
```

* 密钥只从环境变量读取（默认 `VLM_API_KEY`），不写进 settings.json，
  避免明文入库；未设置环境变量时启动日志会给出明确原因并跳过 VLM。
* endpoint 不填完整示例无需照抄——任何兼容 OpenAI chat/completions 的
  视觉接口都可直接使用；不兼容时可自行替换 build_vlm_call_fn 的返回实现。
"""
from __future__ import annotations

import base64
import logging
import os
from typing import Callable, Optional, Tuple
from urllib.parse import urlparse

logger = logging.getLogger("vlm_client")

# call_fn 签名：prompt 文本 + 图片字节 -> 模型文本响应
CallFn = Callable[[str, bytes], str]


def build_vlm_call_fn(settings: dict) -> Tuple[Optional[CallFn], str]:
    """根据 settings["vlm"] 构建 call_fn。

    Returns
    -------
    (call_fn, reason)
        call_fn 为 None 时 reason 说明「为什么没启用」（用于启动日志）；
        call_fn 不为 None 时 reason 说明生效配置（模型/主机）。
    """
    cfg = settings.get("vlm") or {}
    if not isinstance(cfg, dict):
        return None, "vlm 配置需为对象（见 settings.json 示例）"
    if not cfg.get("enabled"):
        return None, "未启用（将 settings.json → vlm.enabled 改为 true 即开启语义标注）"

    endpoint = str(cfg.get("endpoint", "")).strip()
    model = str(cfg.get("model", "")).strip()
    if not endpoint:
        return None, "已启用但缺少 vlm.endpoint（OpenAI 兼容的 chat/completions 地址）"
    if not model:
        return None, "已启用但缺少 vlm.model（模型名）"

    key_env = str(cfg.get("api_key_env", "VLM_API_KEY")).strip() or "VLM_API_KEY"
    api_key = os.environ.get(key_env, "").strip()
    if not api_key:
        return None, (
            f"已启用但环境变量 {key_env} 未设置（密钥只从环境变量读取，避免明文落盘）"
        )

    try:
        timeout = float(cfg.get("timeout_sec", 60))
    except (TypeError, ValueError):
        timeout = 60.0

    host = urlparse(endpoint).netloc or endpoint

    def call_fn(prompt: str, image_bytes: bytes) -> str:
        """OpenAI 兼容视觉调用：prompt + 图片（base64 data URL）。"""
        import requests

        b64 = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "model": model,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                ],
            }],
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"VLM 响应缺少 choices: {str(data)[:200]}")
        content = choices[0].get("message", {}).get("content", "")
        if isinstance(content, list):  # 部分实现返回分段内容
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        return str(content)

    return call_fn, f"已启用: model={model} @ {host}"
