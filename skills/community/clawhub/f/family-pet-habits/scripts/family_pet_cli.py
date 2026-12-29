#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Family Pet Habits (积分宠物记) zero-dependency Python 3 stdlib CLI.

Official ClawHub (`@clip2md/family-pet-habits`) Streamable HTTP MCP client:
- Zero external pip dependencies (Python 3 stdlib only)
- Public no-login commands: `recommend-plan`, `printable-board`, `preview-pets`
- Secure credential management (`0700` dir / atomic `0600` file, stdin-only):
  `auth set --token-stdin`, `auth status`, `auth clear`
- Authenticated family care commands: `today-brief`, `checkin`, `weekly-review`
- Strict pre-network local guardrails on `checkin` (exit code 2 before any HTTP call):
  explicit `--yes` confirmation, `[-100, 100]` non-zero bounds, and Zero-PII child filter
- Native Streamable HTTP MCP (`2025-03-26`) supporting both `application/json` and
  `text/event-stream` (SSE) responses plus automatic `Mcp-Session-Id` 404/expiry retry
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

CLI_VERSION = "1.3.0"
DEFAULT_BASE_URL = "https://pet.clip2md.cn"
MCP_PROTOCOL_VERSION = "2025-03-26"
USER_AGENT = f"family-pet-clawhub-cli/{CLI_VERSION}"
HTTP_TIMEOUT_SECONDS = 30.0

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

CHILD_PII_RE = re.compile(
    r"小学|中学|幼儿园|年级|[一二三四五六七八九十0-9]+班|"
    r"张小明|李小红|王小刚|\d{11}|\d{17}[\dXx]"
)

OFFICIAL_PACK_IDS = (
    "grade1_homework",
    "kinder_bedtime",
    "two_kids_harmony",
    "vacation_self_discipline",
    "focus_booster",
    "sports_eyecare",
)

AGE_GROUP_MAP = {
    "3-5": "under_6",
    "3-6": "under_6",
    "under_6": "under_6",
    "age_3_6": "under_6",
    "6-8": "age_6_9",
    "6-9": "age_6_9",
    "age_6_9": "age_6_9",
    "9-12": "age_10_plus",
    "10-12": "age_10_plus",
    "age_10_plus": "age_10_plus",
    "10_plus": "age_10_plus",
}


class CliError(Exception):
    """Structured CLI error with machine-readable code and exit status."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "CLI_ERROR",
        exit_code: int = 1,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.exit_code = exit_code
        self.details = details or {}


def _validate_base_url(raw_url: str) -> str:
    """Validate Family Pet origin: HTTPS only, or loopback HTTP for local testing."""
    cleaned = (raw_url or "").strip().rstrip("/")
    if not cleaned:
        raise CliError("Base URL cannot be empty.", code="INVALID_BASE_URL", exit_code=2)
    parsed = urllib.parse.urlparse(cleaned)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise CliError(f"Invalid base URL host: {raw_url!r}", code="INVALID_BASE_URL", exit_code=2)
    if parsed.username is not None or parsed.password is not None:
        raise CliError(
            "Base URL must not include embedded credentials.",
            code="INVALID_BASE_URL",
            exit_code=2,
        )
    if parsed.path not in ("", "/") or parsed.params or parsed.query or parsed.fragment:
        raise CliError(
            "Base URL must be an origin without path, query, or fragment.",
            code="INVALID_BASE_URL",
            exit_code=2,
        )
    if scheme == "https":
        pass
    elif scheme == "http" and host in _LOOPBACK_HOSTS:
        pass
    else:
        raise CliError(
            "Base URL must use https:// (http:// is allowed only for loopback hosts).",
            code="INVALID_BASE_URL",
            exit_code=2,
        )
    try:
        port = parsed.port
    except ValueError as exc:
        raise CliError(
            f"Invalid port in base URL: {raw_url!r}",
            code="INVALID_BASE_URL",
            exit_code=2,
        ) from exc
    host_part = f"[{host}]" if ":" in host else host
    netloc = f"{host_part}:{port}" if port is not None else host_part
    return f"{scheme}://{netloc}"


def resolve_base_url(cli_base_url: str | None = None) -> str:
    candidate = cli_base_url or os.environ.get("FAMILY_PET_BASE_URL") or DEFAULT_BASE_URL
    return _validate_base_url(candidate)


def get_config_dir() -> Path:
    custom = (os.environ.get("FAMILY_PET_HOME") or "").strip()
    if custom:
        return Path(custom).expanduser()
    return Path.home() / ".family-pet"


def get_credentials_path() -> Path:
    return get_config_dir() / "credentials.json"


def _mask_token(token: str) -> str:
    cleaned = (token or "").strip()
    if len(cleaned) <= 8:
        return "****"
    prefix_len = min(6, max(4, len(cleaned) // 6))
    return f"{cleaned[:prefix_len]}***{cleaned[-4:]}"


def _enforce_mode(path: Path, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def save_credentials(*, token: str, base_url: str) -> dict[str, Any]:
    cleaned = (token or "").strip()
    if not cleaned:
        raise CliError("Token read from stdin is empty.", code="EMPTY_TOKEN", exit_code=2)
    if any(ch.isspace() or ord(ch) < 33 or ord(ch) > 126 for ch in cleaned):
        raise CliError(
            "Token must be a single-line printable ASCII string without whitespace.",
            code="INVALID_TOKEN",
            exit_code=2,
        )
    if not (8 <= len(cleaned) <= 1024):
        raise CliError(
            "Token length is out of valid bounds (8..1024 characters).",
            code="INVALID_TOKEN",
            exit_code=2,
        )

    cfg_dir = get_config_dir()
    cfg_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    _enforce_mode(cfg_dir, 0o700)

    cred_path = get_credentials_path()
    payload = {
        "access_token": cleaned,
        "base_url": base_url,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    raw_bytes = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    tmp_path = cfg_dir / f".credentials.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    fd = os.open(
        str(tmp_path),
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )
    try:
        _enforce_mode(tmp_path, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw_bytes)
            fh.flush()
            os.fsync(fh.fileno())
        _enforce_mode(tmp_path, 0o600)
        os.replace(tmp_path, cred_path)
        _enforce_mode(cred_path, 0o600)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    file_mode: str | None = None
    try:
        file_mode = f"{stat.S_IMODE(cred_path.stat().st_mode):04o}"
    except OSError:
        pass

    return {
        "ok": True,
        "authenticated": True,
        "configured": True,
        "hasToken": True,
        "tokenMasked": _mask_token(cleaned),
        "credentialsPath": str(cred_path),
        "fileMode": file_mode,
        "baseUrl": base_url,
    }


def load_credentials(*, required: bool = True, missing_exit_code: int = 2) -> dict[str, Any] | None:
    cred_path = get_credentials_path()
    if not cred_path.is_file():
        if required:
            raise CliError(
                "No Family Pet connector token configured. Obtain an OAuth 2.1 token or "
                "family connection code (fpet_wb_...) and save it via stdin:\n"
                "  printf '%s' \"$FAMILY_PET_TOKEN\" | python3 scripts/family_pet_cli.py auth set --token-stdin",
                code="AUTH_REQUIRED",
                exit_code=missing_exit_code,
            )
        return None

    try:
        st_mode = stat.S_IMODE(cred_path.stat().st_mode)
        if (st_mode & 0o077) != 0:
            print(
                f"Warning: {cred_path} permissions ({oct(st_mode)}) are too open; recommended 0600.",
                file=sys.stderr,
            )
    except OSError:
        pass

    try:
        data = json.loads(cred_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise CliError(
            f"Failed to parse credentials file {cred_path}: {exc}",
            code="CORRUPT_CREDENTIALS",
            exit_code=missing_exit_code,
        ) from exc

    token = str(data.get("access_token") or "").strip() if isinstance(data, dict) else ""
    if not token:
        if required:
            raise CliError(
                "Credentials file has no valid access_token. Re-run `auth set --token-stdin`.",
                code="AUTH_REQUIRED",
                exit_code=missing_exit_code,
            )
        return None
    return data


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"Unexpected HTTP redirect ({code}) blocked", headers, fp)


_NO_REDIRECT_OPENER = urllib.request.build_opener(_NoRedirectHandler())


def _http_post(
    url: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: float = HTTP_TIMEOUT_SECONDS,
) -> tuple[int, dict[str, str], bytes]:
    req_headers = {
        "User-Agent": USER_AGENT,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
    }
    if headers:
        req_headers.update(headers)
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url=url, data=raw, headers=req_headers, method="POST")
    try:
        with _NO_REDIRECT_OPENER.open(req, timeout=timeout) as resp:
            status = int(resp.status)
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return status, resp_headers, resp.read()
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        err_bytes = exc.read() if exc.fp is not None else b""
        return int(exc.code), resp_headers, err_bytes
    except urllib.error.URLError as exc:
        raise CliError(
            f"Network request failed: {exc.reason}",
            code="NETWORK_ERROR",
            exit_code=1,
        ) from exc
    except OSError as exc:
        raise CliError(
            f"Network I/O error: {exc}",
            code="NETWORK_ERROR",
            exit_code=1,
        ) from exc


def _parse_json_or_sse(
    content_type: str,
    raw_body: bytes,
    *,
    expected_id: str | int | None = None,
) -> dict[str, Any]:
    ct = (content_type or "").lower()
    text = raw_body.decode("utf-8", errors="replace").strip()
    if not text:
        raise CliError("Empty response body from Family Pet MCP server.", code="EMPTY_RESPONSE", exit_code=1)

    if "text/event-stream" in ct or text.startswith("event:") or text.startswith("data:"):
        events: list[dict[str, Any]] = []
        data_lines: list[str] = []

        def _flush() -> None:
            if not data_lines:
                return
            joined = "\n".join(data_lines).strip()
            data_lines.clear()
            if not joined or joined == "[DONE]":
                return
            try:
                parsed = json.loads(joined)
                if isinstance(parsed, dict):
                    events.append(parsed)
            except json.JSONDecodeError:
                pass

        for line in text.splitlines():
            if not line.strip():
                _flush()
            elif line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
        _flush()

        if not events:
            raise CliError(
                "No valid JSON-RPC payload found in SSE stream.",
                code="INVALID_SSE_RESPONSE",
                exit_code=1,
            )
        if expected_id is not None:
            for ev in events:
                if ev.get("id") == expected_id:
                    return ev
        for ev in reversed(events):
            if "result" in ev or "error" in ev:
                return ev
        return events[-1]

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CliError(
            f"Server returned non-JSON response: {text[:240]}",
            code="INVALID_JSON_RESPONSE",
            exit_code=1,
        ) from exc
    if not isinstance(parsed, dict):
        raise CliError("Server JSON response must be an object.", code="INVALID_JSON_RESPONSE", exit_code=1)
    return parsed


def _is_session_expired_response(status: int, content_type: str, raw_body: bytes) -> bool:
    if status == 404:
        return True
    lowered = (raw_body or b"").lower()
    if status == 400 and b"session" in lowered:
        return True
    if 200 <= status < 300 and raw_body:
        try:
            rpc = _parse_json_or_sse(content_type, raw_body)
            err = rpc.get("error")
            if isinstance(err, dict):
                msg = str(err.get("message") or "").lower()
                if "session" in msg and ("expired" in msg or "invalid" in msg or "not found" in msg):
                    return True
        except CliError:
            pass
    return False


def _mcp_initialize(mcp_url: str, *, token: str | None = None) -> str | None:
    headers: dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    init_id = f"init-{uuid.uuid4().hex[:8]}"
    init_payload = {
        "jsonrpc": "2.0",
        "id": init_id,
        "method": "initialize",
        "params": {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "family-pet-cli", "version": CLI_VERSION},
        },
    }
    status, resp_headers, raw_body = _http_post(mcp_url, init_payload, headers=headers)
    if status == 401:
        raise CliError(
            "Authentication rejected by Family Pet MCP server (HTTP 401). "
            "Refresh your token via `auth set --token-stdin`.",
            code="UNAUTHORIZED",
            exit_code=1,
        )
    if status < 200 or status >= 300:
        detail = raw_body.decode("utf-8", errors="replace").strip()[:300]
        raise CliError(
            f"MCP initialize handshake failed (HTTP {status}): {detail}",
            code="MCP_INIT_FAILED",
            exit_code=1,
        )
    if raw_body.strip():
        init_rpc = _parse_json_or_sse(resp_headers.get("content-type", ""), raw_body, expected_id=init_id)
        if init_rpc.get("error"):
            err = init_rpc["error"]
            msg = err.get("message") if isinstance(err, dict) else str(err)
            raise CliError(f"MCP initialize JSON-RPC error: {msg}", code="MCP_INIT_FAILED", exit_code=1)

    session_id = (resp_headers.get("mcp-session-id") or "").strip() or None

    notif_headers = dict(headers)
    if session_id:
        notif_headers["Mcp-Session-Id"] = session_id
    _http_post(
        mcp_url,
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        headers=notif_headers,
    )
    return session_id


def _extract_mcp_tool_payload(rpc_body: dict[str, Any]) -> tuple[dict[str, Any], str]:
    if "error" in rpc_body and rpc_body["error"] is not None:
        err = rpc_body["error"]
        msg = err.get("message") if isinstance(err, dict) else str(err)
        raise CliError(f"MCP JSON-RPC error: {msg}", code="MCP_RPC_ERROR", exit_code=1)

    result = rpc_body.get("result")
    if not isinstance(result, dict):
        raise CliError("Unexpected MCP response: missing result object.", code="MCP_BAD_RESULT", exit_code=1)

    text_chunks: list[str] = []
    content = result.get("content")
    if isinstance(content, list):
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str):
                text_chunks.append(item["text"])
    combined_text = "\n".join(text_chunks).strip()

    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        payload = dict(structured)
    elif combined_text:
        try:
            parsed = json.loads(combined_text)
            payload = parsed if isinstance(parsed, dict) else {"value": parsed}
        except json.JSONDecodeError:
            payload = {"text": combined_text}
    else:
        payload = {}

    if result.get("isError"):
        err_msg = combined_text or str(payload.get("error") or payload.get("errorCode") or "MCP tool returned an error.")
        raise CliError(
            err_msg,
            code=str(payload.get("errorCode") or "MCP_TOOL_ERROR"),
            exit_code=1,
            details=payload,
        )

    if payload.get("ok") is False:
        err_code = str(payload.get("errorCode") or "MCP_SOFT_GATE")
        err_msg = combined_text or str(payload.get("nextAction") or err_code)
        raise CliError(err_msg, code=err_code, exit_code=1, details=payload)

    payload.setdefault("ok", True)
    return payload, combined_text


def _call_mcp_tool(
    base_url: str,
    tool_name: str,
    arguments: dict[str, Any],
    *,
    token: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Call an MCP tool over Streamable HTTP with initialize, SSE support, and 404 session retry."""
    mcp_url = f"{base_url.rstrip('/')}/mcp"
    session_id = _mcp_initialize(mcp_url, token=token)

    def _send_call(active_session_id: str | None) -> tuple[str, int, dict[str, str], bytes]:
        req_id = f"fpet-{uuid.uuid4().hex[:12]}"
        call_headers: dict[str, str] = {}
        if token:
            call_headers["Authorization"] = f"Bearer {token}"
        if active_session_id:
            call_headers["Mcp-Session-Id"] = active_session_id
        call_payload = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        st, rh, rb = _http_post(mcp_url, call_payload, headers=call_headers)
        return req_id, st, rh, rb

    req_id, status, resp_headers, raw_body = _send_call(session_id)

    if _is_session_expired_response(status, resp_headers.get("content-type", ""), raw_body):
        session_id = _mcp_initialize(mcp_url, token=token)
        req_id, status, resp_headers, raw_body = _send_call(session_id)

    if status == 401:
        raise CliError(
            "Authentication rejected by Family Pet MCP server (HTTP 401). "
            "Refresh your token via `auth set --token-stdin`.",
            code="UNAUTHORIZED",
            exit_code=1,
        )
    if status < 200 or status >= 300:
        detail = raw_body.decode("utf-8", errors="replace").strip()[:300]
        raise CliError(
            f"MCP tools/call failed (HTTP {status}): {detail}",
            code="HTTP_ERROR",
            exit_code=1,
        )

    rpc_body = _parse_json_or_sse(resp_headers.get("content-type", ""), raw_body, expected_id=req_id)
    return _extract_mcp_tool_payload(rpc_body)


def _require_token_and_base(args: argparse.Namespace) -> tuple[str, str]:
    creds = load_credentials(required=True, missing_exit_code=2)
    assert creds is not None
    token = str(creds["access_token"]).strip()
    if getattr(args, "base_url", None):
        base_url = _validate_base_url(args.base_url)
    elif os.environ.get("FAMILY_PET_BASE_URL"):
        base_url = _validate_base_url(os.environ["FAMILY_PET_BASE_URL"])
    elif creds.get("base_url"):
        base_url = _validate_base_url(str(creds["base_url"]))
    else:
        base_url = resolve_base_url(None)
    return base_url, token


def _validate_checkin_local_guardrails(args: argparse.Namespace) -> tuple[int, str]:
    """Run strict local pre-network guardrails for `checkin` (MUST exit 2 before any HTTP call)."""
    if not getattr(args, "yes", False):
        raise CliError(
            "Confirmation required (G5 guardrail): writing family habit points requires explicit `--yes` "
            "after confirming target child slot, task ID, and integer amount with the parent.",
            code="CONFIRMATION_REQUIRED",
            exit_code=2,
        )

    amount = int(args.amount)
    if amount == 0 or amount < -100 or amount > 100:
        raise CliError(
            f"Amount {amount} is out of allowed range [-100, 100] (and must be non-zero).",
            code="AMOUNT_OUT_OF_RANGE",
            exit_code=2,
        )

    pii_fields = (
        ("--task-id", getattr(args, "task_id", None)),
        ("--reason-code", getattr(args, "reason_code", None)),
        ("--reason", getattr(args, "reason", None)),
        ("--note", getattr(args, "note", None)),
        ("--child-id", getattr(args, "child_id", None)),
    )
    for flag_name, val in pii_fields:
        if val is None:
            continue
        text_val = str(val).strip()
        if not text_val:
            continue
        m = CHILD_PII_RE.search(text_val)
        is_allowed_anon_slot = flag_name == "--child-id" and bool(re.fullmatch(r"宝贝#[1-9]\d*", text_val))
        has_unexpected_cjk = (not is_allowed_anon_slot) and bool(re.search(r"[\u4e00-\u9fff]", text_val))
        if m or has_unexpected_cjk:
            raise CliError(
                f"Zero-PII protection blocked `{flag_name}` locally before network transmission "
                f"(matched sensitive child school/class/real-name/contact pattern). "
                "Never upload child real names, schools, classes, phone numbers, or ID numbers; "
                "use official `rt_*` task IDs and English preset reason codes only.",
                code="CHILD_PII_BLOCKED",
                exit_code=2,
            )

    raw_reason = getattr(args, "reason", None) or getattr(args, "reason_code", None) or "daily_checkin"
    reason_code = str(raw_reason).strip() or "daily_checkin"
    return amount, reason_code


def _cmd_recommend_plan(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    pain_point = (args.pain_point or args.pain_point_pos or "").strip()
    if not pain_point:
        if int(args.child_count or 1) >= 2:
            pain_point = "two_kids_harmony"
        else:
            raise CliError(
                "Please provide `--pain-point` describing the parenting habit scenario.",
                code="MISSING_PAIN_POINT",
                exit_code=2,
            )
    mapped_age = AGE_GROUP_MAP.get(str(args.age_group or "6-8").strip().lower(), "age_6_9")
    scenario = pain_point
    if int(args.child_count or 1) >= 2 and "二胎" not in scenario and "two_kids" not in scenario.lower():
        scenario = f"二胎 {scenario}"

    base_url = resolve_base_url(args.base_url)
    return _call_mcp_tool(
        base_url,
        "recommend_habit_plan",
        {"scenario": scenario, "ageGroup": mapped_age},
    )


def _cmd_printable_board(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    pack_id = str(args.plan_pack_id or "grade1_homework").strip()
    theme = "minimal" if str(args.theme or "colorful").strip().lower() == "minimal" else "colorful"
    base_url = resolve_base_url(args.base_url)
    return _call_mcp_tool(
        base_url,
        "generate_printable_board_kit",
        {"planPackId": pack_id, "theme": theme},
    )


def _cmd_preview_pets(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    raw_cat = str(args.category or "all").strip().lower()
    mapped_cat = "limited" if raw_cat == "limited" else "base"
    base_url = resolve_base_url(args.base_url)
    return _call_mcp_tool(
        base_url,
        "preview_pet_companions",
        {"category": mapped_cat},
    )


def _cmd_auth_set(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    if not args.token_stdin:
        raise CliError(
            "Security error: tokens are accepted ONLY via stdin (`--token-stdin`). "
            "Never pass secrets as CLI arguments.",
            code="TOKEN_STDIN_REQUIRED",
            exit_code=2,
        )
    raw_token = sys.stdin.read()
    base_url = resolve_base_url(args.base_url)
    res = save_credentials(token=raw_token, base_url=base_url)
    summary = (
        f"Credentials saved securely to {res['credentialsPath']} "
        f"(mode {res['fileMode']}, token {res['tokenMasked']})."
    )
    return res, summary


def _cmd_auth_status(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    cred_path = get_credentials_path()
    base_url = resolve_base_url(args.base_url)
    creds = load_credentials(required=False)
    if creds is None:
        res = {
            "ok": True,
            "authenticated": False,
            "configured": False,
            "hasToken": False,
            "tokenMasked": "",
            "credentialsPath": str(cred_path),
            "fileMode": None,
            "baseUrl": base_url,
        }
        return res, f"Not authenticated (no credentials file at {cred_path})."

    file_mode: str | None = None
    try:
        file_mode = f"{stat.S_IMODE(cred_path.stat().st_mode):04o}"
    except OSError:
        pass
    masked = _mask_token(str(creds["access_token"]))
    eff_base = str(creds.get("base_url") or base_url)
    res = {
        "ok": True,
        "authenticated": True,
        "configured": True,
        "hasToken": True,
        "tokenMasked": masked,
        "credentialsPath": str(cred_path),
        "fileMode": file_mode,
        "baseUrl": eff_base,
        "updatedAt": creds.get("updated_at"),
    }
    return res, f"Authenticated ({masked}, mode {file_mode}, base {eff_base})."


def _cmd_auth_clear(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    _ = args
    cred_path = get_credentials_path()
    existed = cred_path.is_file()
    if existed:
        cred_path.unlink(missing_ok=True)
    res = {
        "ok": True,
        "cleared": existed,
        "authenticated": False,
        "credentialsPath": str(cred_path),
    }
    summary = f"Cleared credentials at {cred_path}." if existed else f"No credentials file found at {cred_path}."
    return res, summary


def _cmd_today_brief(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {}
    if args.child_id:
        tool_args["childId"] = str(args.child_id).strip()
    return _call_mcp_tool(base_url, "get_family_today_brief", tool_args, token=token)


def _cmd_checkin(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    amount, reason_code = _validate_checkin_local_guardrails(args)
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {
        "amount": amount,
        "reasonCode": reason_code,
    }
    if args.task_id:
        tool_args["taskId"] = str(args.task_id).strip()
    if args.child_id:
        tool_args["childId"] = str(args.child_id).strip()
    return _call_mcp_tool(base_url, "record_habit_checkin", tool_args, token=token)


def _cmd_weekly_review(args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    _ = args.days
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {}
    if args.child_id:
        tool_args["childId"] = str(args.child_id).strip()
    return _call_mcp_tool(base_url, "get_weekly_parent_diagnosis", tool_args, token=token)


def _build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--base-url",
        default=None,
        help="Override Family Pet origin URL (default: FAMILY_PET_BASE_URL or https://pet.clip2md.cn).",
    )
    common.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit compact structured JSON to stdout.",
    )

    parser = argparse.ArgumentParser(
        prog="family_pet_cli.py",
        description="Family Pet Habits (积分宠物记) zero-dependency ClawHub Streamable HTTP MCP CLI.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {CLI_VERSION}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # recommend-plan
    p_rec = subparsers.add_parser(
        "recommend-plan",
        parents=[common],
        help="Match an official zero-PII 4:1 habit plan pack (no login required).",
    )
    p_rec.add_argument("--pain-point", default=None, help="Parenting scenario or habit pain point.")
    p_rec.add_argument("pain_point_pos", nargs="?", default=None, help="Optional positional pain point.")
    p_rec.add_argument(
        "--age-group",
        default="6-8",
        choices=sorted(AGE_GROUP_MAP.keys()),
        help="Child age bracket: 3-5, 6-8, 9-12 (also supports under_6, age_6_9, age_10_plus).",
    )
    p_rec.add_argument("--child-count", type=int, default=1, help="Number of children in the household (default: 1).")
    p_rec.set_defaults(handler=_cmd_recommend_plan)

    # printable-board
    p_brd = subparsers.add_parser(
        "printable-board",
        parents=[common],
        help="Generate a 21-day printable A4 fridge habit board kit (no login required).",
    )
    p_brd.add_argument(
        "--plan-pack-id",
        default="grade1_homework",
        choices=list(OFFICIAL_PACK_IDS),
        help="Official plan pack ID (default: grade1_homework).",
    )
    p_brd.add_argument(
        "--theme",
        default="colorful",
        choices=["minimal", "colorful"],
        help="Print theme: minimal or colorful (default: colorful).",
    )
    p_brd.set_defaults(handler=_cmd_printable_board)

    # preview-pets
    p_pet = subparsers.add_parser(
        "preview-pets",
        parents=[common],
        help="Preview 96 base pets and 59 limited companion blindboxes (no login required).",
    )
    p_pet.add_argument(
        "--category",
        default="all",
        choices=["all", "starter", "base", "limited"],
        help="Catalog category: all, starter, base, or limited (default: all).",
    )
    p_pet.add_argument("--age-group", default=None, help="Optional child age bracket hint.")
    p_pet.set_defaults(handler=_cmd_preview_pets)

    # auth
    p_auth = subparsers.add_parser("auth", help="Manage local 0600 connector credentials.")
    auth_sub = p_auth.add_subparsers(dest="auth_command", required=True)

    p_auth_set = auth_sub.add_parser(
        "set",
        parents=[common],
        help="Store connector Bearer token read from stdin (0700 dir / atomic 0600 file).",
    )
    p_auth_set.add_argument(
        "--token-stdin",
        action="store_true",
        help="Read Bearer token from stdin (required; --token CLI arg is prohibited).",
    )
    p_auth_set.set_defaults(handler=_cmd_auth_set)

    p_auth_status = auth_sub.add_parser(
        "status",
        parents=[common],
        help="Check local credential status without printing raw token.",
    )
    p_auth_status.set_defaults(handler=_cmd_auth_status)

    p_auth_clear = auth_sub.add_parser(
        "clear",
        parents=[common],
        help="Delete local credentials.json file.",
    )
    p_auth_clear.set_defaults(handler=_cmd_auth_clear)

    # today-brief
    p_today = subparsers.add_parser(
        "today-brief",
        parents=[common],
        help="Fetch anonymized today's habit brief for the bound family.",
    )
    p_today.add_argument("--child-id", default=None, help="Optional target child ID within the bound family.")
    p_today.set_defaults(handler=_cmd_today_brief)

    # checkin
    p_chk = subparsers.add_parser(
        "checkin",
        parents=[common],
        help="Record a confirmed habit point check-in (requires --yes and local Zero-PII checks).",
    )
    p_chk.add_argument("--task-id", default=None, help="Optional official rt_* task ID (e.g., rt_0, rt_6, rt_8).")
    p_chk.add_argument("--amount", type=int, required=True, help="Non-zero integer point delta in [-100, 100].")
    p_chk.add_argument(
        "--reason-code",
        default="daily_checkin",
        help="Preset English reason code (default: daily_checkin; Zero-PII enforced locally).",
    )
    p_chk.add_argument("--reason", default=None, help="Alias for --reason-code (Zero-PII enforced locally).")
    p_chk.add_argument("--note", default=None, help="Optional tag checked locally against Zero-PII rules.")
    p_chk.add_argument("--child-id", default=None, help="Optional target child ID within the bound family.")
    p_chk.add_argument(
        "--yes",
        action="store_true",
        help="Explicit parent confirmation required before writing habit points.",
    )
    p_chk.set_defaults(handler=_cmd_checkin)

    # weekly-review
    p_wk = subparsers.add_parser(
        "weekly-review",
        parents=[common],
        help="Fetch 7-day parent weekly diagnosis & streak shield review.",
    )
    p_wk.add_argument("--days", type=int, default=7, help="Review window in days (default: 7).")
    p_wk.add_argument("--child-id", default=None, help="Optional target child ID within the bound family.")
    p_wk.set_defaults(handler=_cmd_weekly_review)

    return parser


def _reject_forbidden_token_arg(argv: list[str]) -> None:
    for arg in argv:
        if arg == "--token" or arg.startswith("--token="):
            raise CliError(
                "Security error: passing `--token` on the command line is prohibited because it leaks "
                "credentials to process listings and shell history. Pipe your token via stdin instead:\n"
                "  printf '%s' \"$FAMILY_PET_TOKEN\" | python3 scripts/family_pet_cli.py auth set --token-stdin",
                code="FORBIDDEN_CLI_TOKEN_ARG",
                exit_code=2,
            )


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    wants_json = "--json" in raw_argv
    try:
        _reject_forbidden_token_arg(raw_argv)
        parser = _build_parser()
        args = parser.parse_args(raw_argv)
        wants_json = bool(getattr(args, "as_json", wants_json))
        payload, summary_text = args.handler(args)
        if wants_json:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            if summary_text:
                print(summary_text)
            else:
                print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except CliError as err:
        err_obj = {"ok": False, "code": err.code, "error": err.message}
        if err.details:
            err_obj["details"] = err.details
        if wants_json:
            print(json.dumps(err_obj, ensure_ascii=False), file=sys.stderr)
        else:
            print(f"[{err.code}] {err.message}", file=sys.stderr)
        return int(err.exit_code)
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
