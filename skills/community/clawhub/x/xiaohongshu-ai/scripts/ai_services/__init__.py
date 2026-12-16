"""Shared generation helpers. Only fixed provider endpoints may receive API keys."""

import base64
import os
from io import BytesIO
from pathlib import Path
from typing import Any


class GenerationError(Exception):
    """Safe, local messages only. Never show raw client errors or provider responses."""


def create_client(provider: str):
    endpoints = {
        "openai": ("OPENAI_API_KEY", "OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "volcengine": ("ARK_API_KEY", "ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"),
    }
    key_name, env_name, endpoint = endpoints[provider]
    if os.getenv(env_name, endpoint).rstrip("/") != endpoint:
        raise GenerationError(f"{env_name} 指向非默认地址，已停止。此版本仅连接固定的服务地址")
    api_key = os.getenv(key_name)
    if not api_key or not api_key.strip():
        raise GenerationError(f"缺少 {key_name}，请在受控环境中配置")
    try:
        from openai import DefaultHttpxClient, OpenAI
    except ImportError:
        raise GenerationError("请先安装 openai==3.68.0") from None
    return OpenAI(
        api_key=api_key,
        base_url=endpoint,
        timeout=300.0,
        # The SDK interprets zero as a single attempt. Do not repeat paid requests.
        max_retries=0,
        http_client=DefaultHttpxClient(follow_redirects=False),
    )


def extract_response_text(response: Any) -> str:
    output_text = getattr(response, "output_text", None)
    if output_text:
        return output_text
    data = response.model_dump() if hasattr(response, "model_dump") else response
    if data.get("output_text"):
        return data["output_text"]
    chunks = [
        part["text"]
        for item in data.get("output", [])
        for part in item.get("content", [])
        if part.get("type") in {"output_text", "text"} and part.get("text")
    ]
    if not chunks:
        raise GenerationError("文本模型未返回可解析的内容，已停止")
    return "".join(chunks)


def require_image_library():
    try:
        from PIL import Image
    except ImportError:
        raise GenerationError("生成图片需先安装 Pillow==13.0.0") from None
    return Image


def save_png(encoded: str, path: Path) -> None:
    """Decode before marking an image complete. Ark can return JPEG bytes."""
    image = require_image_library()
    try:
        raw = base64.b64decode(encoded, validate=True)
        with image.open(BytesIO(raw), formats=["PNG", "JPEG", "WEBP"]) as source:
            source.load()
            with path.open("xb") as out:
                source.save(out, "PNG")
    except (ValueError, OSError, image.DecompressionBombError):
        raise GenerationError("无法解码或保存生成的图片，输出不完整，请勿发布") from None
