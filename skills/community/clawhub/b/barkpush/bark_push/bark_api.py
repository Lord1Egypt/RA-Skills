from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def validate_push_url(url: str, *, allow_loopback_http: bool = True) -> str:
    """Validate that the Bark endpoint uses HTTPS (or loopback HTTP for local testing only)."""
    cleaned = (url or "").strip().rstrip("/")
    if not cleaned:
        raise ValueError("default_push_url 不能为空")
    parsed = urlparse(cleaned)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError(f"无效的 Bark 服务地址（缺少主机名）：{cleaned}")
    if parsed.username or parsed.password:
        raise ValueError("Bark 服务地址不允许内嵌用户名或密码")
    if scheme == "https":
        return cleaned
    if scheme == "http" and allow_loopback_http and host in _LOOPBACK_HOSTS:
        return cleaned
    raise ValueError(
        "Bark 服务地址必须使用 https://（仅本地回环地址允许 http:// 用于本地调试）"
    )


def redact_secrets(text: str, secrets: list[str] | tuple[str, ...] = ()) -> str:
    """Mask device keys or ciphertexts before returning or logging diagnostic text."""
    out = (text or "").strip()
    for secret in secrets:
        s = (secret or "").strip()
        if s and len(s) >= 2:
            out = out.replace(s, "[REDACTED]")
    return out[:500]


class _NoRedirectHandler(HTTPRedirectHandler):
    def http_error_302(self, req, fp, code, msg, headers):
        raise HTTPError(req.full_url, code, f"Blocked HTTP redirect ({code})", headers, fp)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


@dataclass(frozen=True)
class BarkResponse:
    ok: bool
    status_code: int
    data: dict[str, Any] | None
    error: str | None


class BarkClient:
    def __init__(self, base_url: str, *, allow_loopback_http: bool = True) -> None:
        self._base_url = validate_push_url(base_url, allow_loopback_http=allow_loopback_http)
        self._opener = build_opener(_NoRedirectHandler())

    def push_json(self, payload: dict[str, Any], timeout_s: float = 10.0) -> BarkResponse:
        send_payload = dict(payload)
        secrets = [
            str(send_payload.get("device_key") or ""),
            str(send_payload.get("ciphertext") or ""),
        ]
        url = self._resolve_url(send_payload)
        body_bytes = json.dumps(send_payload, ensure_ascii=False).encode("utf-8")
        req = Request(url, data=body_bytes, method="POST")
        req.add_header("Content-Type", "application/json; charset=utf-8")
        try:
            with self._opener.open(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = self._safe_json(raw)
                status = int(resp.status)
                ok = 200 <= status < 300
                err = None if ok else redact_secrets(raw, secrets)
                return BarkResponse(ok=ok, status_code=status, data=data, error=err)
        except HTTPError as e:
            raw = ""
            try:
                raw = e.read().decode("utf-8", errors="replace") if e.fp is not None else str(e)
            except Exception:
                raw = str(e)
            redacted = redact_secrets(raw or str(e), secrets)
            return BarkResponse(
                ok=False,
                status_code=int(getattr(e, "code", 0) or 0),
                data=self._safe_json(raw),
                error=redacted,
            )
        except URLError as e:
            return BarkResponse(ok=False, status_code=0, data=None, error=redact_secrets(str(e), secrets))
        except Exception as e:
            return BarkResponse(ok=False, status_code=0, data=None, error=redact_secrets(str(e), secrets))

    def _resolve_url(self, payload: dict[str, Any]) -> str:
        if payload.get("_use_push_path") is True:
            payload.pop("_use_push_path", None)
            if self._base_url.endswith("/push"):
                return self._base_url
            return f"{self._base_url}/push"
        payload.pop("_use_push_path", None)
        return self._base_url

    def _safe_json(self, raw: str) -> dict[str, Any] | None:
        raw = (raw or "").strip()
        if not raw:
            return None
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
            return {"data": data}
        except Exception:
            return None
