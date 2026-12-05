#!/usr/bin/env python3
"""
Check that this skill can call Vidau.

Prints Python, the public skill name, where the API key was found (never the key),
the API address in use, whether the model cache directory is writable, and whether balance and the model list returned HTTP 200.
On HTTP 401, names the address that was called.
"""
import json
import os
import sys
from typing import Optional
from urllib.error import URLError
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client
import query_models

SKILL_MD = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "SKILL.md")


def _redact(text: str, secret: Optional[str]) -> str:
    if secret and secret in text:
        return text.replace(secret, "[redacted]")
    return text


def _skill_name() -> str:
    try:
        with open(os.path.abspath(SKILL_MD), "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return ""
    marker = text.find("\n---", 3)
    frontmatter = text if marker < 0 else text[:marker]
    for line in frontmatter.splitlines():
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'")
    return ""


def _report(label: str, detail: str, status: str) -> None:
    print(f"{label:<12} {detail:<64} {status}")


def _hint(status: Optional[int], base: str) -> Optional[str]:
    if status != 401:
        return None
    return (
        f"hint: this request used {base}. "
        "If this key belongs to another address, set VIDAU_API_BASE to that address."
    )


def _get(url: str, api_key: str) -> tuple:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    try:
        raw, status = api_client.read_request("GET", url, headers=headers, timeout=30)
    except api_client.APIError as exc:
        message = api_client.error_text(exc.body) or str(exc)
        return exc.code, _redact(message, api_key), None
    except URLError as exc:
        return None, _redact(str(exc.reason), api_key), None
    body = _redact(raw.decode("utf-8", errors="replace"), api_key)
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        return status, "response is not valid JSON", None
    return status, "", payload


def main() -> None:
    failed = False
    name = _skill_name()
    if name == api_client.PUBLIC_SKILL_NAME:
        _report("name", name, "OK")
    else:
        failed = True
        shown = name or "(missing)"
        _report("name", f"{shown} (expected {api_client.PUBLIC_SKILL_NAME})", "FAIL")

    version = sys.version.split()[0]
    _report("python", version, "OK")

    found = api_client.find_api_key()
    if found is None:
        _report("api_key", "missing", "FAIL")
        print(
            "hint: set VIDAU_API_KEY in the environment that runs this skill. "
            "On OpenClaw, set apiKey / env.VIDAU_API_KEY on "
            f'skills.entries "{api_client.PUBLIC_SKILL_NAME}" in ~/.openclaw/openclaw.json. '
            'Old entries "vidau" and "vidau video generator" are still read.'
        )
        sys.exit(1)

    api_key, source = found
    _report("api_key", f"configured (source: {source})", "OK")

    base = api_client.get_api_base()
    _report("api_base", _redact(base, api_key) if api_client.is_https_url(base) else "(invalid HTTPS address)", "")
    if not api_client.is_https_url(base):
        sys.exit(1)

    cache_path = os.path.abspath(query_models._cache_path())
    cache_dir = os.path.dirname(cache_path)
    cache_shown = _redact(cache_path, api_key)
    if os.path.isdir(cache_dir) and os.access(cache_dir, os.W_OK):
        _report("model_cache", f"writable {cache_shown}", "OK")
    else:
        _report("model_cache", f"not writable {cache_shown}", "FAIL")

    balance_url = f"{base}/v1/credits/balance"
    status, message, payload = _get(balance_url, api_key)
    hint = _hint(status, base)
    if status == 200 and isinstance(payload, dict) and "total_available" in payload:
        total = payload.get("total_available")
        _report("credits", f"HTTP 200  total_available={total}", "OK")
    else:
        failed = True
        detail = message or "no total_available"
        shown_status = status if status is not None else "error"
        _report("credits", f"HTTP {shown_status} {detail} @ {balance_url}", "FAIL")

    if hint:
        print(hint)
        sys.exit(1)

    query = urlencode({"categories": "video/generations"})
    models_url = f"{base}/v1/models?{query}"
    status, message, payload = _get(models_url, api_key)
    hint = _hint(status, base)
    data = payload.get("data") if isinstance(payload, dict) else None
    if (
        status == 200
        and isinstance(payload, dict)
        and payload.get("object") == "list"
        and isinstance(data, list)
        and data
    ):
        _report("models", f"HTTP 200  {len(data)} models", "OK")
    else:
        failed = True
        if status == 200:
            detail = "no video models"
        else:
            detail = message or "request failed"
        shown_status = status if status is not None else "error"
        _report("models", f"HTTP {shown_status} {detail} @ {models_url}", "FAIL")

    if hint:
        print(hint)

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
