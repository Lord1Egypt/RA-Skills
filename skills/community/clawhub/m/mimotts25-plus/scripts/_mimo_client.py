#!/usr/bin/env python3
"""Shared hardened HTTP client and validators for Xiaomi MiMo V2.5 TTS scripts.

Security controls:
- Strict allowlist of official Xiaomi MiMo HTTPS endpoints only (global / cn).
- Rejects non-HTTPS schemes, embedded credentials, custom ports, and arbitrary hosts.
- Blocks all HTTP redirects and verifies final response origin before reading body.
- Validates voice-clone audio files (regular file, suffix, magic bytes, <= 10 MB Base64).
- Validates output file extension and writes audio atomically.
"""

from __future__ import annotations

import base64
import io
import json
import os
import ssl
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

DEFAULT_REGION = "global"

OFFICIAL_ENDPOINTS: Dict[str, str] = {
    "global": "https://api.xiaomimimo.com/v1",
    "cn": "https://token-plan-cn.xiaomimimo.com/v1",
}

_CANONICAL_COMPLETIONS_URLS: Dict[str, str] = {
    "api.xiaomimimo.com": "https://api.xiaomimimo.com/v1/chat/completions",
    "token-plan-cn.xiaomimimo.com": "https://token-plan-cn.xiaomimimo.com/v1/chat/completions",
}

ALLOWED_HOSTS = frozenset(_CANONICAL_COMPLETIONS_URLS.keys())
ALLOWED_OUTPUT_FORMATS = ("mp3", "wav", "pcm", "pcm16")
ALLOWED_OUTPUT_EXTENSIONS = frozenset({".mp3", ".wav", ".pcm"})
PCM_SAMPLE_RATE = 24000
PCM_CHANNELS = 1
PCM_SAMPLE_WIDTH = 2  # 16-bit signed little-endian

CLONE_MIME_BY_SUFFIX: Dict[str, str] = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
}
# Official MiMo docs require the Base64-encoded voice sample string to be <= 10 MB.
MAX_CLONE_BASE64_BYTES = 10 * 1024 * 1024
# Base64 expands 3 bytes -> 4 bytes; raw input larger than this can never fit in 10 MB Base64.
MAX_CLONE_RAW_BYTES = (MAX_CLONE_BASE64_BYTES // 4) * 3

RETRYABLE_HTTP_CODES = frozenset({429, 500, 502, 503, 504})
DEFAULT_TIMEOUT_SECONDS = 60

PRESET_VOICES_V25 = (
    "mimo_default",
    "冰糖",
    "茉莉",
    "苏打",
    "白桦",
    "Mia",
    "Chloe",
    "Milo",
    "Dean",
)

PRESET_VOICES_V2 = (
    "mimo_default",
    "default_zh",
    "default_en",
    "mimo_male",
    "mimo_child",
    "mimo_cantonese",
    "mimo_sichuan",
)


class MimoTtsError(Exception):
    """Domain error raised for validation, configuration, or API failures."""


@dataclass(frozen=True)
class TtsResult:
    """Structured synthesis result returned by MiMo TTS API calls."""

    audio_bytes: bytes
    final_text_preview: Optional[str] = None
    chunks: int = 1


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject all HTTP redirects so credentials and audio payloads cannot leave the allowlisted origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"Blocked HTTP redirect ({code}) to prevent credential or payload forwarding",
            headers,
            fp,
        )


def resolve_endpoint(region: Optional[str] = None) -> Tuple[str, str]:
    """Resolve and strictly validate the official Xiaomi MiMo completions URL.

    Returns a tuple of ``(canonical_completions_url, allowed_host)`` using only
    hardcoded official HTTPS endpoint literals.
    """
    if region is not None:
        normalized_region = region.strip().lower()
        if normalized_region not in OFFICIAL_ENDPOINTS:
            allowed = ", ".join(sorted(OFFICIAL_ENDPOINTS))
            raise MimoTtsError(f"不支持的集群区域 '{region}'，可选值: {allowed}")
        base = OFFICIAL_ENDPOINTS[normalized_region]
        host = urllib.parse.urlsplit(base).hostname
        assert host in _CANONICAL_COMPLETIONS_URLS
        return _CANONICAL_COMPLETIONS_URLS[host], host

    raw_env = os.environ.get("MIMO_API_BASE", "").strip()
    if not raw_env:
        default_host = "api.xiaomimimo.com"
        return _CANONICAL_COMPLETIONS_URLS[default_host], default_host

    parsed = urllib.parse.urlsplit(raw_env)
    if parsed.scheme.lower() != "https":
        raise MimoTtsError(
            "安全限制: MIMO_API_BASE 必须使用 https:// 协议，且仅允许小米 MiMo 官方端点。"
        )
    if parsed.username is not None or parsed.password is not None:
        raise MimoTtsError("安全限制: MIMO_API_BASE 不允许包含内嵌账号或密码。")
    if parsed.port is not None and parsed.port != 443:
        raise MimoTtsError("安全限制: MIMO_API_BASE 仅允许标准 HTTPS 端口 (443)。")
    if parsed.query or parsed.fragment:
        raise MimoTtsError("安全限制: MIMO_API_BASE 不允许包含查询参数或片段。")

    host = (parsed.hostname or "").rstrip(".").lower()
    if host not in _CANONICAL_COMPLETIONS_URLS:
        allowed_urls = ", ".join(OFFICIAL_ENDPOINTS.values())
        raise MimoTtsError(
            f"安全限制: 不允许非官方 API 域名 '{host or raw_env}'。"
            f"仅支持小米 MiMo 官方 HTTPS 端点: {allowed_urls}"
        )

    normalized_path = parsed.path.rstrip("/")
    if normalized_path not in ("", "/v1"):
        raise MimoTtsError(
            f"安全限制: MIMO_API_BASE 路径 '{parsed.path}' 无效，仅允许 '/v1'。"
        )

    # Return static canonical literal URL rather than forwarding the raw env string.
    return _CANONICAL_COMPLETIONS_URLS[host], host


def get_api_key() -> str:
    """Read MIMO_API_KEY from the environment without logging its value."""
    api_key = os.environ.get("MIMO_API_KEY", "").strip()
    if not api_key:
        raise MimoTtsError(
            "请设置 MIMO_API_KEY 环境变量。获取密钥: https://platform.xiaomimimo.com/"
        )
    return api_key


def default_extension_for_format(fmt: str, *, stream: bool = False) -> str:
    """Return the default file extension for a requested audio format and stream mode."""
    if stream:
        return ".pcm" if fmt in ("pcm", "pcm16") else ".wav"
    if fmt in ("pcm", "pcm16"):
        return ".pcm"
    return f".{fmt}"


def resolve_output_path(
    explicit_output: Optional[str],
    fmt: str,
    *,
    stream: bool = False,
) -> Path:
    """Resolve and validate the target output audio file path."""
    if fmt not in ALLOWED_OUTPUT_FORMATS:
        raise MimoTtsError(
            f"不支持的音频格式 '{fmt}'，官方支持格式: {', '.join(ALLOWED_OUTPUT_FORMATS)}"
        )

    raw_output = (explicit_output or "").strip()
    if not raw_output:
        raw_output = os.environ.get("MIMO_OUTPUT", "").strip()
    if not raw_output:
        raw_output = f"output{default_extension_for_format(fmt, stream=stream)}"

    output_path = Path(raw_output)
    suffix = output_path.suffix.lower()
    if suffix not in ALLOWED_OUTPUT_EXTENSIONS:
        allowed_ext = ", ".join(sorted(ALLOWED_OUTPUT_EXTENSIONS))
        raise MimoTtsError(
            f"输出文件扩展名 '{suffix or '(无)'}' 不受支持，仅允许音频扩展名: {allowed_ext}"
        )
    if stream and suffix == ".mp3":
        raise MimoTtsError(
            "流式模式 (--stream) 返回 24kHz PCM16 音频，请输出为 .wav（自动封装）或 .pcm 文件。"
        )
    return output_path


def _is_valid_mp3_magic(data: bytes) -> bool:
    if len(data) < 4:
        return False
    if data[:3] == b"ID3":
        return True
    # Allow up to 64 leading NUL padding bytes before the first MPEG audio sync frame
    idx = 0
    limit = min(len(data) - 2, 64)
    while idx < limit and data[idx] == 0x00:
        idx += 1
    b0, b1 = data[idx], data[idx + 1]
    return b0 == 0xFF and (b1 & 0xE0) == 0xE0 and (b1 & 0x18) != 0x08 and (b1 & 0x06) != 0x00


def _is_valid_wav_magic(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] in (b"RIFF", b"RF64") and data[8:12] == b"WAVE"


def encode_voice_sample(file_path: str) -> Tuple[str, str]:
    """Validate and Base64-encode a local MP3/WAV voice sample for voice cloning.

    Validates regular file type, allowed extension, binary audio magic header,
    and the official <= 10 MB Base64 size limit so non-audio files cannot be uploaded.
    """
    path = Path(file_path)
    if not path.exists():
        raise MimoTtsError(f"音频文件不存在: {file_path}")
    if not path.is_file():
        raise MimoTtsError(f"音频路径不是普通文件: {file_path}")

    suffix = path.suffix.lower()
    mime = CLONE_MIME_BY_SUFFIX.get(suffix)
    if not mime:
        raise MimoTtsError(f"不支持的音频格式: {suffix or '(无)'}，仅支持 .mp3 / .wav")

    try:
        file_size = path.stat().st_size
    except OSError as exc:
        raise MimoTtsError(f"无法读取音频文件信息: {exc}") from exc

    if file_size == 0:
        raise MimoTtsError(f"音频文件为空: {file_path}")
    if file_size > MAX_CLONE_RAW_BYTES:
        raise MimoTtsError(
            "音频文件过大: 经 Base64 编码后将超过官方 10 MB 上限，请压缩或裁剪样本（建议原始文件 <= 7.5 MB）。"
        )

    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise MimoTtsError(f"读取音频文件失败: {exc}") from exc

    if suffix == ".wav" and not _is_valid_wav_magic(raw_bytes):
        raise MimoTtsError("文件内容校验失败: 不是有效的 WAV 音频（缺少 RIFF/WAVE 文件头）。")
    if suffix == ".mp3" and not _is_valid_mp3_magic(raw_bytes):
        raise MimoTtsError("文件内容校验失败: 不是有效的 MP3 音频（缺少 ID3 或 MPEG 帧头）。")

    voice_b64 = base64.b64encode(raw_bytes).decode("ascii")
    data_uri = f"data:{mime};base64,{voice_b64}"
    if len(data_uri) > MAX_CLONE_BASE64_BYTES:
        raise MimoTtsError("Base64 编码后的音频超过官方 10 MB 上限。")

    return data_uri, mime


def pcm16_to_wav_bytes(pcm_bytes: bytes) -> bytes:
    """Wrap raw 24kHz 16-bit mono little-endian PCM bytes in a standard WAV container."""
    if not pcm_bytes:
        raise MimoTtsError("流式响应未返回 PCM 音频数据")
    if len(pcm_bytes) % PCM_SAMPLE_WIDTH != 0:
        raise MimoTtsError("流式返回的 PCM16 字节长度不是偶数，数据可能已损坏")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(PCM_CHANNELS)
        wav_file.setsampwidth(PCM_SAMPLE_WIDTH)
        wav_file.setframerate(PCM_SAMPLE_RATE)
        wav_file.writeframes(pcm_bytes)
    return buf.getvalue()


def _build_opener() -> urllib.request.OpenerDirector:
    ssl_ctx = ssl.create_default_context()
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl_ctx),
        _NoRedirectHandler(),
    )


def _retry_delay(exc: urllib.error.HTTPError, attempt: int) -> float:
    retry_after = exc.headers.get("Retry-After") if exc.headers else None
    if retry_after:
        try:
            seconds = float(retry_after)
            if 0 < seconds <= 30:
                return seconds
        except ValueError:
            pass
    return float(2 ** attempt)


def _format_http_error(code: int, err_body: str, host: str) -> str:
    msg = f"API error {code}: {err_body}"
    if code == 401:
        other = "--region cn" if host == "api.xiaomimimo.com" else "--region global"
        msg += (
            f"\n提示: 当前请求端点为 {host}。"
            f"普通开放平台 Key (platform.xiaomimimo.com) 请用 --region global，"
            f"Token Plan 专用 Key 请用 --region cn（可尝试切换 {other}）。"
        )
    return msg


def _verify_response_origin(resp) -> None:
    final_parsed = urllib.parse.urlsplit(resp.geturl())
    final_host = (final_parsed.hostname or "").rstrip(".").lower()
    if final_parsed.scheme.lower() != "https" or final_host not in ALLOWED_HOSTS:
        raise MimoTtsError(
            f"安全限制: 响应来源不受信任 ({resp.geturl()})，已中止读取。"
        )


def call_tts_api_detailed(
    payload: dict,
    api_key: str,
    *,
    region: Optional[str] = None,
    max_retries: int = 3,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    is_voice_clone: bool = False,
) -> TtsResult:
    """Send a non-streaming TTS request and return audio bytes plus metadata."""
    if max_retries < 1:
        raise MimoTtsError("--max-retries 必须 >= 1")

    completions_url, host = resolve_endpoint(region=region)

    if is_voice_clone:
        print(
            f"[MiMo TTS] 正在上传声音克隆样本与文本至小米 MiMo 官方 HTTPS 端点 ({host})。"
            "请确认您拥有该音频样本的合法授权。",
            file=sys.stderr,
        )

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        completions_url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "api-key": api_key,
        },
        method="POST",
    )
    opener = _build_opener()

    body: Optional[dict] = None
    for attempt in range(max_retries):
        try:
            with opener.open(req, timeout=timeout) as resp:
                _verify_response_origin(resp)
                raw_resp = resp.read()
            try:
                body = json.loads(raw_resp.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise MimoTtsError(f"API 返回了无效 JSON: {exc}") from exc
            break
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code in RETRYABLE_HTTP_CODES and attempt < max_retries - 1:
                wait = _retry_delay(exc, attempt)
                print(
                    f"[MiMo TTS] HTTP {exc.code}，{wait:.0f}s 后重试 ({attempt + 1}/{max_retries - 1})...",
                    file=sys.stderr,
                )
                time.sleep(wait)
                continue
            raise MimoTtsError(_format_http_error(exc.code, err_body, host)) from exc
        except MimoTtsError:
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < max_retries - 1:
                wait = float(2 ** attempt)
                print(
                    f"[MiMo TTS] 网络异常 ({exc})，{wait:.0f}s 后重试 ({attempt + 1}/{max_retries - 1})...",
                    file=sys.stderr,
                )
                time.sleep(wait)
                continue
            raise MimoTtsError(f"请求在 {max_retries} 次尝试后失败: {exc}") from exc

    if not isinstance(body, dict):
        raise MimoTtsError("API 返回格式异常")

    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise MimoTtsError("API 响应缺少 choices 字段")

    first = choices[0] if isinstance(choices[0], dict) else {}
    finish_reason = first.get("finish_reason")
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    audio_obj = message.get("audio") if isinstance(message.get("audio"), dict) else {}
    audio_b64 = audio_obj.get("data")
    final_preview = message.get("final_text_preview")

    if not isinstance(audio_b64, str) or not audio_b64.strip():
        if finish_reason == "content_filter":
            raise MimoTtsError("请求被小米 MiMo 内容安全审核拦截 (finish_reason=content_filter)，请调整输入文本。")
        raise MimoTtsError("API 响应未返回音频数据 (message.audio.data 为空)")

    try:
        audio_bytes = base64.b64decode(audio_b64, validate=True)
    except Exception as exc:
        raise MimoTtsError(f"解码返回音频 Base64 失败: {exc}") from exc

    if not audio_bytes:
        raise MimoTtsError("解码后的音频数据为空")

    return TtsResult(
        audio_bytes=audio_bytes,
        final_text_preview=final_preview if isinstance(final_preview, str) else None,
        chunks=1,
    )


def call_tts_api(
    payload: dict,
    api_key: str,
    *,
    region: Optional[str] = None,
    max_retries: int = 3,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    is_voice_clone: bool = False,
) -> bytes:
    """Backward-compatible wrapper returning synthesized audio bytes."""
    return call_tts_api_detailed(
        payload,
        api_key,
        region=region,
        max_retries=max_retries,
        timeout=timeout,
        is_voice_clone=is_voice_clone,
    ).audio_bytes


def call_tts_api_stream(
    payload: dict,
    api_key: str,
    *,
    region: Optional[str] = None,
    max_retries: int = 3,
    timeout: int = 120,
    is_voice_clone: bool = False,
    wrap_wav: bool = True,
) -> TtsResult:
    """Send an SSE streaming TTS request (pcm16) to an allowlisted official MiMo HTTPS endpoint.

    Collects 24kHz PCM16LE mono chunks and optionally wraps them into a WAV container using
    Python's standard-library ``wave`` module (zero external dependencies).
    """
    if max_retries < 1:
        raise MimoTtsError("--max-retries 必须 >= 1")

    completions_url, host = resolve_endpoint(region=region)

    if is_voice_clone:
        print(
            f"[MiMo TTS] 正在上传声音克隆样本与文本至小米 MiMo 官方 HTTPS 端点 ({host})。"
            "请确认您拥有该音频样本的合法授权。",
            file=sys.stderr,
        )

    stream_payload = dict(payload)
    audio_cfg = dict(stream_payload.get("audio") or {})
    audio_cfg["format"] = "pcm16"
    stream_payload["audio"] = audio_cfg
    stream_payload["stream"] = True

    data = json.dumps(stream_payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        completions_url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "api-key": api_key,
        },
        method="POST",
    )
    opener = _build_opener()

    for attempt in range(max_retries):
        pcm_chunks = bytearray()
        chunk_count = 0
        final_preview: Optional[str] = None
        finish_reason: Optional[str] = None
        try:
            with opener.open(req, timeout=timeout) as resp:
                _verify_response_origin(resp)
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        event = json.loads(data_str)
                    except json.JSONDecodeError as exc:
                        raise MimoTtsError(f"流式响应包含无效 JSON: {exc}") from exc

                    choices = event.get("choices")
                    if not isinstance(choices, list) or not choices:
                        continue
                    first = choices[0] if isinstance(choices[0], dict) else {}
                    if first.get("finish_reason"):
                        finish_reason = str(first["finish_reason"])
                    delta = first.get("delta") if isinstance(first.get("delta"), dict) else {}
                    if isinstance(delta.get("final_text_preview"), str):
                        final_preview = delta["final_text_preview"]
                    audio_obj = delta.get("audio") if isinstance(delta.get("audio"), dict) else {}
                    audio_b64 = audio_obj.get("data")
                    if isinstance(audio_b64, str) and audio_b64.strip():
                        try:
                            pcm_chunks.extend(base64.b64decode(audio_b64, validate=True))
                        except Exception as exc:
                            raise MimoTtsError(f"解码流式音频块 Base64 失败: {exc}") from exc
                        chunk_count += 1
            break
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code in RETRYABLE_HTTP_CODES and attempt < max_retries - 1:
                wait = _retry_delay(exc, attempt)
                print(
                    f"[MiMo TTS] HTTP {exc.code}，{wait:.0f}s 后重试 ({attempt + 1}/{max_retries - 1})...",
                    file=sys.stderr,
                )
                time.sleep(wait)
                continue
            raise MimoTtsError(_format_http_error(exc.code, err_body, host)) from exc
        except MimoTtsError:
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < max_retries - 1:
                wait = float(2 ** attempt)
                print(
                    f"[MiMo TTS] 流式网络异常 ({exc})，{wait:.0f}s 后重试 ({attempt + 1}/{max_retries - 1})...",
                    file=sys.stderr,
                )
                time.sleep(wait)
                continue
            raise MimoTtsError(f"流式请求在 {max_retries} 次尝试后失败: {exc}") from exc

    if not pcm_chunks:
        if finish_reason == "content_filter":
            raise MimoTtsError("请求被小米 MiMo 内容安全审核拦截 (finish_reason=content_filter)，请调整输入文本。")
        raise MimoTtsError("流式响应未返回任何音频数据")

    audio_bytes = pcm16_to_wav_bytes(bytes(pcm_chunks)) if wrap_wav else bytes(pcm_chunks)
    return TtsResult(
        audio_bytes=audio_bytes,
        final_text_preview=final_preview,
        chunks=chunk_count,
    )


def write_audio_atomic(output_path: Path, audio_bytes: bytes) -> Path:
    """Write validated audio bytes atomically to output_path, creating parent directories."""
    suffix = output_path.suffix.lower()
    if suffix not in ALLOWED_OUTPUT_EXTENSIONS:
        allowed_ext = ", ".join(sorted(ALLOWED_OUTPUT_EXTENSIONS))
        raise MimoTtsError(f"不允许写入非音频扩展名 '{suffix}'，仅允许: {allowed_ext}")
    if not audio_bytes:
        raise MimoTtsError("音频内容为空，取消写入。")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            dir=str(output_path.parent),
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(audio_bytes)
        tmp_path.replace(output_path)
        tmp_path = None
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
    return output_path
