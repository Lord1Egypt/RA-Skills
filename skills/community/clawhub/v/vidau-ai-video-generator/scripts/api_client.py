#!/usr/bin/env python3
"""
Vidau API client: sends HTTP requests and logs method and status only.
Log path is set by env VIDAU_API_LOG; default is ~/vidau_api.log so one log file is used regardless of cwd.
VIDAU_API_LOG=off disables the log. The file is created and kept owner read/write only (0600).
API Key is read from env VIDAU_API_KEY first. That is enough for Claude Code,
Codex, Cursor, and any other agent. If unset, OpenClaw config
~/.openclaw/openclaw.json is also read: skills.entries["vidau-video-generator"],
then skills.entries["vidau video generator"], then skills.entries.vidau.
"""
import json
import os
import re
import stat
import socket
import time
from datetime import datetime
from typing import Optional, Tuple
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from http.client import HTTPException
from urllib.error import HTTPError, URLError

LOG_PATH = os.environ.get("VIDAU_API_LOG", os.path.join(os.path.expanduser("~"), "vidau_api.log"))
LOG_MAX_BYTES = 1024 * 1024
DEFAULT_API_BASE = "https://www.vidau.ai/router"
PUBLIC_SKILL_NAME = "vidau-video-generator"
RETRYABLE_HTTP = {429, 500, 502, 503, 504}
READ_ATTEMPTS = 3


def get_api_base() -> str:
    """Router base URL. VIDAU_API_BASE overrides the default when it is set."""
    raw = os.environ.get("VIDAU_API_BASE", "").strip()
    return (raw or DEFAULT_API_BASE).rstrip("/")


def error_text(body: str) -> str:
    """Prefer error.message, then a top-level message, otherwise the raw body."""
    if not body:
        return ""
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        return ""
    if not isinstance(payload, dict):
        return ""
    error = payload.get("error")
    if isinstance(error, dict) and error.get("message"):
        return str(error["message"])
    if payload.get("message"):
        return str(payload["message"])
    return ""


_CONFIG_PATH = os.path.expanduser("~/.openclaw/openclaw.json")
_SKILL_ENTRIES = (PUBLIC_SKILL_NAME, "vidau video generator", "vidau")
_PRIMARY_ENV = "VIDAU_API_KEY"
_PROVIDER_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
_ENV_ID_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,127}$")
_SHORTHAND_RE = re.compile(r"^\$\{([A-Z][A-Z0-9_]{0,127})\}$|^\$([A-Z][A-Z0-9_]{0,127})$")
_FILE_SEGMENT_RE = re.compile(r"^(?:[^~]|~0|~1)*$")
_REDACTED = {
    "__OPENCLAW_REDACTED__",
    "REDACTED",
    "xoxb-REDACTED",
    "xapp-REDACTED",
    "***",
    "[redacted]",
    "[REDACTED]",
    "[REDACTED_PRIVATE_KEY]",
    "[REDACTED CREDENTIAL]",
}
_DEFAULT_FILE_MAX_BYTES = 1024 * 1024


def missing_key_message() -> str:
    """Tell the user the public skill name. Do not include a secret."""
    return (
        "Error: VIDAU_API_KEY is not set. "
        "Get an API key at https://www.vidau.ai/router/keys, "
        "then set VIDAU_API_KEY in the environment that runs this skill. "
        "On OpenClaw you can instead set apiKey or env.VIDAU_API_KEY on "
        f'skills.entries "{PUBLIC_SKILL_NAME}".'
    )


def find_api_key() -> Optional[Tuple[str, str]]:
    """
    Return (key, source). Source names the place and never the secret.
    Prefer an already injected VIDAU_API_KEY. Otherwise read the OpenClaw skill
    entry: env.VIDAU_API_KEY, then apiKey (plaintext, ${ENV}, env ref, or file ref).
    The public name is checked first, then the old spaced name, then vidau.
    Exec and store refs stay with OpenClaw, which injects them before a skill run.
    """
    current = _usable_secret(os.environ.get(_PRIMARY_ENV))
    if current:
        return current, "environment"

    cfg = _load_config()
    if cfg is None:
        return None

    skills = cfg.get("skills")
    entries = skills.get("entries") if isinstance(skills, dict) else None
    if not isinstance(entries, dict):
        return None

    for name in _SKILL_ENTRIES:
        entry = entries.get(name)
        if not isinstance(entry, dict):
            continue
        resolved = _key_from_entry(cfg, entry)
        if resolved:
            return resolved, f"openclaw.json:{name}"
    return None


def get_api_key() -> Optional[str]:
    """API key only. Use find_api_key when the caller also needs the source."""
    found = find_api_key()
    if found is None:
        return None
    return found[0]


def _load_config() -> Optional[dict]:
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeError, TypeError, RecursionError):
        return None
    if not isinstance(cfg, dict):
        return None
    return cfg


def _usable_secret(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or text in _REDACTED or not text.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in text):
        return None
    return text


def _key_from_entry(cfg: dict, entry: dict) -> Optional[str]:
    env = entry.get("env")
    if isinstance(env, dict):
        from_env = _usable_secret(env.get(_PRIMARY_ENV))
        if from_env:
            return from_env
    return _resolve_secret_input(cfg, entry.get("apiKey"))


def _resolve_secret_input(cfg: dict, value: object) -> Optional[str]:
    if isinstance(value, str):
        match = _SHORTHAND_RE.match(value.strip())
        if match:
            return _usable_secret(os.environ.get(match.group(1) or match.group(2)))
        return _usable_secret(value)

    ref = _secret_ref(value)
    if ref is None:
        return None
    if ref["source"] == "env":
        return _resolve_env_ref(cfg, ref)
    if ref["source"] == "file":
        return _resolve_file_ref(cfg, ref)
    return None


def _secret_ref(value: object) -> Optional[dict]:
    if not isinstance(value, dict) or set(value) != {"source", "provider", "id"}:
        return None
    source = value.get("source")
    provider = value.get("provider")
    ref_id = value.get("id")
    if source not in ("env", "file", "exec", "store"):
        return None
    if not isinstance(provider, str) or not _PROVIDER_RE.match(provider):
        return None
    if not isinstance(ref_id, str):
        return None
    ref_id = ref_id.strip()
    if source in ("env", "store") and not _ENV_ID_RE.match(ref_id):
        return None
    if source == "file" and not _valid_file_id(ref_id):
        return None
    if source == "exec" and not _valid_exec_id(ref_id):
        return None
    return {"source": source, "provider": provider, "id": ref_id}


def _valid_file_id(value: str) -> bool:
    if value == "value":
        return True
    if not value.startswith("/"):
        return False
    return all(_FILE_SEGMENT_RE.match(part) for part in value[1:].split("/"))


def _valid_exec_id(value: str) -> bool:
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._:/#-]{0,255}$", value):
        return False
    return all(part not in (".", "..") for part in value.split("/"))


def _provider_config(cfg: dict, source: str, provider_name: str) -> Optional[dict]:
    secrets = cfg.get("secrets") if isinstance(cfg.get("secrets"), dict) else {}
    providers = secrets.get("providers") if isinstance(secrets.get("providers"), dict) else {}
    defaults = secrets.get("defaults") if isinstance(secrets.get("defaults"), dict) else {}
    configured = providers.get(provider_name)
    configured_source = configured.get("source") if isinstance(configured, dict) else None
    default_alias = defaults.get(source)
    if not isinstance(default_alias, str) or not default_alias.strip():
        default_alias = "default"
    else:
        default_alias = default_alias.strip()

    if configured_source != source and source == "env" and provider_name == default_alias:
        return {"source": "env"}
    if not isinstance(configured, dict) or configured_source != source:
        return None
    return configured


def _resolve_env_ref(cfg: dict, ref: dict) -> Optional[str]:
    provider = _provider_config(cfg, "env", ref["provider"])
    if provider is None:
        return None
    allowlist = provider.get("allowlist")
    if isinstance(allowlist, list) and ref["id"] not in allowlist:
        return None
    return _usable_secret(os.environ.get(ref["id"]))


def _resolve_file_ref(cfg: dict, ref: dict) -> Optional[str]:
    provider = _provider_config(cfg, "file", ref["provider"])
    if provider is None:
        return None
    path = provider.get("path")
    if not isinstance(path, str) or not path.strip():
        return None
    max_bytes = provider.get("maxBytes")
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        max_bytes = _DEFAULT_FILE_MAX_BYTES
    mode = provider.get("mode") or "json"
    text = _read_private_text(path.strip(), max_bytes)
    if text is None:
        return None

    if text.startswith("\ufeff"):
        text = text[1:]
    if mode == "singleValue":
        if ref["id"] != "value":
            return None
        if text.endswith("\r\n"):
            text = text[:-2]
        elif text.endswith("\n"):
            text = text[:-1]
        return _usable_secret(text)

    try:
        payload = json.loads(text)
    except (ValueError, RecursionError):
        return None
    if not isinstance(payload, dict):
        return None
    found = _json_pointer(payload, ref["id"])
    return _usable_secret(found)


def _json_pointer(doc: object, pointer: str) -> object:
    if not pointer.startswith("/"):
        return None
    node = doc
    for raw in pointer[1:].split("/"):
        segment = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict):
            if segment not in node:
                return None
            node = node[segment]
            continue
        if isinstance(node, list):
            if segment != "0" and (not segment.isdigit() or segment.startswith("0")):
                return None
            index = int(segment)
            if index >= len(node):
                return None
            node = node[index]
            continue
        return None
    return node


def _read_private_text(path: str, max_bytes: int) -> Optional[str]:
    expanded = os.path.abspath(os.path.expanduser(path))
    try:
        listed = os.lstat(expanded)
    except (OSError, ValueError, OverflowError):
        return None
    if stat.S_ISLNK(listed.st_mode) or not stat.S_ISREG(listed.st_mode):
        return None
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(expanded, flags)
    except (OSError, ValueError, OverflowError):
        return None
    try:
        info = os.fstat(fd)
        if info.st_ino != listed.st_ino or info.st_dev != listed.st_dev:
            return None
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            return None
        if not hasattr(os, "getuid") or info.st_uid != os.getuid() or info.st_mode & 0o077:
            return None
        if info.st_size > max_bytes:
            return None
        data = os.read(fd, max_bytes + 1)
    except (OSError, ValueError, OverflowError):
        return None
    finally:
        os.close(fd)
    if len(data) > max_bytes:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


class APIError(Exception):
    """HTTP error with status code and response body for caller to log."""
    def __init__(self, message: str, status_code: int, body: str = "", retry_after: Optional[float] = None):
        super().__init__(message)
        self.code = status_code
        self.body = body
        self.retry_after = retry_after


def _log_disabled() -> bool:
    return os.environ.get("VIDAU_API_LOG", "").strip().lower() == "off"


def _write_log(method: str, status: Optional[int]) -> None:
    if _log_disabled():
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(LOG_PATH, flags, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as log:
            info = os.fstat(log.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or (hasattr(os, "getuid") and info.st_uid != os.getuid()):
                return
            if hasattr(os, "fchmod"):
                os.fchmod(log.fileno(), 0o600)
            if info.st_size >= LOG_MAX_BYTES:
                os.ftruncate(log.fileno(), 0)
            log.write(f"{datetime.now().isoformat()} {method} {status or 'request failed'}\n")
    except (OSError, ValueError):
        pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def is_https_url(url: str) -> bool:
    try:
        parts = urlsplit(url)
        return (
            parts.scheme == "https" and bool(parts.hostname)
            and parts.username is None and parts.password is None
            and not any(c.isspace() or ord(c) < 32 for c in url)
            and chr(92) not in url
        )
    except ValueError:
        return False


def video_url(payload: dict) -> str:
    video = payload.get("video")
    url = video.get("url") if isinstance(video, dict) else None
    return url if isinstance(url, str) and is_https_url(url) and chr(96) not in url else ""


def public_task(payload: dict) -> dict:
    """Copy a task and drop a video URL that is not safe to show."""
    task = dict(payload)
    video = task.get("video")
    if not isinstance(video, dict):
        return task

    copied = dict(video)
    safe = video_url(payload)
    if safe:
        copied["url"] = safe
    else:
        copied.pop("url", None)
    task["video"] = copied
    return task


def task_json(payload: dict) -> str:
    return json.dumps(public_task(payload), ensure_ascii=False)


def _retry_after_seconds(headers) -> Optional[float]:
    if headers is None:
        return None
    raw = headers.get("Retry-After")
    if raw is None:
        return None
    try:
        seconds = float(str(raw).strip())
    except (TypeError, ValueError):
        return None
    if seconds != seconds or seconds < 0:
        return None
    return min(seconds, 30.0)


def retry_delay(attempt: int, retry_after: Optional[float] = None) -> float:
    """Seconds to wait before another read. Honor a numeric Retry-After, otherwise back off."""
    if isinstance(retry_after, (int, float)) and not isinstance(retry_after, bool):
        seconds = float(retry_after)
        if seconds == seconds and seconds >= 0:
            return min(seconds, 30.0)
    if attempt < 0:
        attempt = 0
    return min(8.0, 0.5 * (2 ** attempt))


def read_request(
    method: str,
    url: str,
    headers: Optional[dict] = None,
    data: Optional[bytes] = None,
    timeout: float = 30,
) -> Tuple[bytes, int]:
    """Send a read that does not create a video. Retry brief network errors and HTTP 429/500/502/503/504."""
    for attempt in range(READ_ATTEMPTS):
        try:
            return api_request(method, url, headers=headers, data=data, timeout=timeout)
        except APIError as exc:
            if exc.code not in RETRYABLE_HTTP or attempt + 1 >= READ_ATTEMPTS:
                raise
            time.sleep(retry_delay(attempt, exc.retry_after))
        except URLError:
            if attempt + 1 >= READ_ATTEMPTS:
                raise
            time.sleep(retry_delay(attempt, None))
    raise URLError("request failed")


def api_request(
    method: str,
    url: str,
    headers: Optional[dict] = None,
    data: Optional[bytes] = None,
    timeout: float = 30,
) -> Tuple[bytes, int]:
    """Send a bounded HTTPS request without following redirects."""
    if not is_https_url(url) or urlsplit(url).fragment:
        raise URLError("API address must use HTTPS without credentials or fragments")
    authorization = (headers or {}).get("Authorization", "")
    key = authorization[len("Bearer "):] if authorization.startswith("Bearer ") else ""
    limit = 8 * 1024 * 1024
    status = None

    def read(response):
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise URLError("API response exceeds 8 MiB")
        if key:
            raw = raw.replace(key.encode("ascii"), b"[REDACTED]")
            encoded_key = json.dumps(key)[1:-1].encode("ascii")
            if encoded_key != key.encode("ascii"):
                raw = raw.replace(encoded_key, b"[REDACTED]")
        return raw

    try:
        req = Request(url, data=data, headers=headers or {}, method=method)
        with build_opener(_NoRedirect()).open(req, timeout=timeout) as resp:
            status = resp.status
            return read(resp), status
    except HTTPError as exc:
        status = exc.code
        try:
            with exc:
                body = "" if 300 <= status < 400 else read(exc).decode("utf-8", errors="replace")
        except (OSError, HTTPException):
            body = ""
        message = "API redirect refused" if 300 <= status < 400 else "API request failed"
        raise APIError(message, status, body, _retry_after_seconds(exc.headers)) from None
    except URLError as exc:
        if isinstance(exc.reason, socket.gaierror):
            raise URLError("DNS resolution failed") from None
        if isinstance(exc.reason, str):
            raise URLError(exc.reason.replace(key, "[REDACTED]") if key else exc.reason) from None
        raise URLError(type(exc.reason).__name__) from None
    except (OSError, HTTPException, ValueError) as exc:
        raise URLError(type(exc).__name__) from None
    finally:
        _write_log(method, status)
