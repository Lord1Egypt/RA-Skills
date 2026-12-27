#!/usr/bin/env python3
"""Minimal standard-library Streamable HTTP MCP client for Flight Scout Skill.

Performs the full MCP session lifecycle:
    POST initialize -> POST notifications/initialized -> POST tools/call / tools/list -> DELETE /mcp

Works without an API key (keyless anonymous trial for search/calendar/explore/hidden-city-sync
and free airport lookup). When a real FLIGHT_SCOUT_API_KEY is configured it is sent as X-API-Key.
"""
from __future__ import annotations

import argparse
import gzip
from http.client import IncompleteRead
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zlib


DEFAULT_BASE_URL = "https://www.flightscout.fly"
DEFAULT_TIMEOUT_SECONDS = 60
DELETE_TIMEOUT_SECONDS = 5
SKILL_USER_AGENT = "FlightScout-Skill/1.1"
MCP_PROTOCOL_VERSION = "2025-06-18"
MCP_CLIENT_NAME = "flight-scout-skill"
MCP_CLIENT_VERSION = "1.1.0"
REGISTER_URL = "https://www.flightscout.fly/register"

_PLACEHOLDER_API_KEYS = frozenset(
    {"", "fs_live_replace_me", "fs_live_your_api_key", "replace_me", "your_api_key"}
)
_TRANSIENT_HTTP_STATUSES = frozenset({502, 503, 504})


def load_local_env() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or os.getenv(key):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ[key] = value


def real_api_key(value: str | None = None) -> str:
    raw = os.getenv("FLIGHT_SCOUT_API_KEY", "") if value is None else value
    key = str(raw or "").strip()
    if key.lower() in _PLACEHOLDER_API_KEYS:
        return ""
    return key


def resolve_mcp_url(base_url: str | None = None) -> str:
    explicit = str(base_url or "").strip()
    if explicit:
        candidate = explicit.rstrip("/")
    else:
        env_mcp = os.getenv("FLIGHT_SCOUT_MCP_URL", "").strip()
        if env_mcp:
            candidate = env_mcp.rstrip("/")
        else:
            base = os.getenv("FLIGHT_SCOUT_API_BASE_URL", "").strip() or DEFAULT_BASE_URL
            candidate = base.rstrip("/")
    if candidate.endswith("/mcp"):
        return candidate
    return f"{candidate}/mcp"


def resolve_timeout(timeout: int | str | None = None) -> int:
    raw = os.getenv("FLIGHT_SCOUT_API_TIMEOUT_SECONDS", "") if timeout is None else timeout
    text = str(raw or "").strip()
    try:
        value = int(text) if text else DEFAULT_TIMEOUT_SECONDS
    except (TypeError, ValueError):
        value = DEFAULT_TIMEOUT_SECONDS
    return max(5, min(120, value))


def read_response(response):
    try:
        data = response.read()
        headers = getattr(response, "headers", None) or {}
        encoding = ""
        try:
            encoding = str(headers.get("Content-Encoding", "") or "").lower()
        except Exception:
            encoding = ""
        if "gzip" in encoding:
            data = gzip.decompress(data)
        if isinstance(data, bytes):
            return data.decode("utf-8", errors="replace")
        return str(data)
    except (IncompleteRead, gzip.BadGzipFile, EOFError, zlib.error, UnicodeDecodeError):
        return None


def parse_jsonrpc_body(body):
    """Parse an MCP JSON or SSE (text/event-stream) response body."""
    text = str(body or "").strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    last_obj = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("data:"):
            continue
        chunk = stripped[5:].strip()
        if not chunk or chunk == "[DONE]":
            continue
        try:
            parsed = json.loads(chunk)
        except Exception:
            continue
        if isinstance(parsed, dict):
            last_obj = parsed
    return last_obj


def _normalize_headers(headers) -> dict[str, str]:
    try:
        return {str(k).lower(): str(v) for k, v in dict(headers or {}).items()}
    except Exception:
        return {}


def _http_request(
    url,
    *,
    method: str = "POST",
    payload: dict | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=data, headers=dict(headers or {}), method=method.upper())
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = read_response(resp)
            status = int(getattr(resp, "status", 200) or 200)
            resp_headers = _normalize_headers(getattr(resp, "headers", None))
            if raw is None:
                return {
                    "ok": False,
                    "status": status,
                    "headers": resp_headers,
                    "body": None,
                    "parsed": None,
                    "code": "incomplete_response",
                    "message": "Incomplete response from MCP endpoint",
                    "retryable": True,
                    "transient": True,
                }
            return {
                "ok": True,
                "status": status,
                "headers": resp_headers,
                "body": raw,
                "parsed": None,
                "code": "",
                "message": "",
                "retryable": False,
                "transient": False,
            }
    except HTTPError as exc:
        raw = read_response(exc)
        status = int(getattr(exc, "code", 0) or 0)
        resp_headers = _normalize_headers(getattr(exc, "headers", None))
        parsed = parse_jsonrpc_body(raw) if raw is not None else None
        return {
            "ok": False,
            "status": status,
            "headers": resp_headers,
            "body": raw,
            "parsed": parsed,
            "code": f"http_{status}" if status else "http_error",
            "message": str(exc),
            "retryable": status in _TRANSIENT_HTTP_STATUSES,
            "transient": False,
        }
    except (URLError, TimeoutError, OSError, IncompleteRead, gzip.BadGzipFile, EOFError, zlib.error) as exc:
        is_incomplete = isinstance(exc, (IncompleteRead, gzip.BadGzipFile, EOFError, zlib.error))
        return {
            "ok": False,
            "status": 0,
            "headers": {},
            "body": None,
            "parsed": None,
            "code": "incomplete_response" if is_incomplete else "network_error",
            "message": str(exc) or type(exc).__name__,
            "retryable": True,
            "transient": True,
        }


def _http_error_payload(result: dict) -> dict:
    parsed = result.get("parsed")
    status = int(result.get("status") or 0)
    if isinstance(parsed, dict):
        err = parsed.get("error")
        if isinstance(err, dict):
            raw_code = err.get("code")
            if isinstance(raw_code, str) and raw_code:
                code = raw_code
            else:
                code = f"http_{status}" if status else "jsonrpc_error"
            payload = {
                "code": code,
                "message": str(err.get("message") or "MCP endpoint error"),
            }
            if isinstance(raw_code, int) and not isinstance(raw_code, bool):
                payload["rpc_code"] = raw_code
        elif isinstance(err, str) and err:
            payload = {"code": err, "message": str(parsed.get("message") or err)}
        else:
            detail = parsed.get("detail")
            payload = {
                "code": result.get("code") or (f"http_{status}" if status else "http_error"),
                "message": str(detail) if detail else str(result.get("message") or result.get("code") or "HTTP error"),
            }
    else:
        payload = {
            "code": result.get("code") or (f"http_{status}" if status else "http_error"),
            "message": str(result.get("message") or "MCP request failed"),
        }
    if status:
        payload["http_status"] = status
    if result.get("transient"):
        payload["transient"] = True
    return payload


def _rpc_post(
    endpoint: str,
    payload: dict,
    *,
    session_id: str | None = None,
    protocol_version: str | None = None,
    api_key: str = "",
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "Accept-Encoding": "gzip",
        "User-Agent": SKILL_USER_AGENT,
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    if protocol_version:
        headers["MCP-Protocol-Version"] = protocol_version
    if api_key:
        headers["X-API-Key"] = api_key
    attempt = 0
    while True:
        result = _http_request(endpoint, method="POST", payload=payload, headers=headers, timeout=timeout)
        if result["ok"]:
            parsed = parse_jsonrpc_body(result["body"])
            result["parsed"] = parsed
            if parsed is None and str(result["body"] or "").strip():
                # Malformed body: treat as invalid response (not retried).
                pass
            return result
        if attempt == 0 and result.get("retryable"):
            attempt += 1
            continue
        return result


def _delete_session(endpoint: str, session_id: str, *, api_key: str = "") -> None:
    if not session_id:
        return
    headers = {"User-Agent": SKILL_USER_AGENT, "Mcp-Session-Id": session_id}
    if api_key:
        headers["X-API-Key"] = api_key
    try:
        _http_request(endpoint, method="DELETE", headers=headers, timeout=DELETE_TIMEOUT_SECONDS)
    except Exception:
        pass


def _envelope(*, request_id: str = "", data=None, meta: dict | None = None, error: dict | None = None) -> dict:
    return {
        "request_id": str(request_id or ""),
        "data": data,
        "meta": dict(meta or {}),
        "error": error,
    }


def _extract_tool_result(result_obj: dict) -> tuple[dict | None, bool]:
    if not isinstance(result_obj, dict):
        return None, False
    structured = result_obj.get("structuredContent")
    if isinstance(structured, dict):
        return structured, bool(result_obj.get("isError"))
    content = result_obj.get("content")
    if isinstance(content, list):
        for item in content:
            if not isinstance(item, dict) or item.get("type") != "text":
                continue
            raw_text = str(item.get("text") or "")
            try:
                parsed = json.loads(raw_text)
                if isinstance(parsed, dict):
                    return parsed, bool(result_obj.get("isError"))
            except Exception:
                return {"text": raw_text}, bool(result_obj.get("isError"))
    return None, bool(result_obj.get("isError"))


def _call_mcp_method(
    method_name: str,
    params: dict,
    *,
    tool_name: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    timeout: int | None = None,
) -> dict:
    endpoint = resolve_mcp_url(base_url)
    timeout_seconds = resolve_timeout(timeout)
    key = real_api_key(api_key)
    meta = {
        "transport": "mcp_api_key" if key else "mcp_keyless_trial",
        "method": method_name,
    }
    if tool_name:
        meta["tool"] = tool_name

    session_id = ""
    try:
        init_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": MCP_CLIENT_NAME, "version": MCP_CLIENT_VERSION},
            },
        }
        init_result = _rpc_post(endpoint, init_payload, api_key=key, timeout=timeout_seconds)
        if not init_result["ok"]:
            error = _http_error_payload(init_result)
            return _envelope(meta=meta, error=error)
        parsed = init_result.get("parsed")
        if not isinstance(parsed, dict):
            return _envelope(
                meta=meta,
                error={
                    "code": "invalid_response",
                    "message": "Invalid JSON-RPC response from MCP initialize",
                    "http_status": init_result["status"],
                },
            )
        if isinstance(parsed.get("error"), dict):
            err = parsed["error"]
            return _envelope(
                meta=meta,
                error={
                    "code": "jsonrpc_error",
                    "message": str(err.get("message") or "MCP initialize error"),
                    "rpc_code": err.get("code"),
                },
            )
        init_rpc_result = parsed.get("result") if isinstance(parsed.get("result"), dict) else {}
        session_id = str(init_result["headers"].get("mcp-session-id") or "").strip()
        protocol_version = str(
            init_result["headers"].get("mcp-protocol-version")
            or init_rpc_result.get("protocolVersion")
            or MCP_PROTOCOL_VERSION
        )

        notif_result = _rpc_post(
            endpoint,
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            session_id=session_id or None,
            protocol_version=protocol_version,
            api_key=key,
            timeout=timeout_seconds,
        )
        if not notif_result["ok"]:
            return _envelope(meta=meta, error=_http_error_payload(notif_result))

        call_payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": method_name,
            "params": params if isinstance(params, dict) else {},
        }
        call_result = _rpc_post(
            endpoint,
            call_payload,
            session_id=session_id or None,
            protocol_version=protocol_version,
            api_key=key,
            timeout=timeout_seconds,
        )
        if not call_result["ok"]:
            return _envelope(meta=meta, error=_http_error_payload(call_result))
        call_parsed = call_result.get("parsed")
        if not isinstance(call_parsed, dict):
            return _envelope(
                meta=meta,
                error={
                    "code": "invalid_response",
                    "message": f"Invalid JSON-RPC response from MCP {method_name}",
                    "http_status": call_result["status"],
                },
            )
        if isinstance(call_parsed.get("error"), dict):
            err = call_parsed["error"]
            return _envelope(
                meta=meta,
                error={
                    "code": "jsonrpc_error",
                    "message": str(err.get("message") or f"MCP {method_name} error"),
                    "rpc_code": err.get("code"),
                },
            )
        rpc_result = call_parsed.get("result")
        if not isinstance(rpc_result, dict):
            return _envelope(
                meta=meta,
                error={"code": "invalid_response", "message": f"MCP {method_name} returned no result object"},
            )

        meta["http_status"] = call_result["status"]
        request_id = str(call_result["headers"].get("x-request-id") or "")

        if method_name == "tools/list":
            tools = rpc_result.get("tools")
            return _envelope(request_id=request_id, data={"tools": tools if isinstance(tools, list) else []}, meta=meta)

        payload, is_error = _extract_tool_result(rpc_result)
        if isinstance(payload, dict) and payload.get("request_id"):
            request_id = str(payload.get("request_id") or request_id)
        if is_error or (isinstance(payload, dict) and payload.get("error")):
            if isinstance(payload, dict):
                raw_err = payload.get("error")
                if isinstance(raw_err, dict):
                    code = str(raw_err.get("code") or "mcp_tool_error")
                    message = str(raw_err.get("message") or code)
                elif isinstance(raw_err, str) and raw_err:
                    code = raw_err
                    message = str(payload.get("message") or raw_err)
                else:
                    code = "mcp_tool_error"
                    message = str(payload.get("message") or "MCP tool returned an error")
                error = {"code": code, "message": message}
                for extra_key in ("register_url", "retry_after_seconds", "limit_reason", "request_id"):
                    if payload.get(extra_key) is not None:
                        error[extra_key] = payload.get(extra_key)
                meta["is_error"] = True
            else:
                error = {"code": "mcp_tool_error", "message": "MCP tool returned an error"}
            return _envelope(request_id=request_id, meta=meta, error=error)

        if payload is None:
            return _envelope(
                request_id=request_id,
                meta=meta,
                error={"code": "invalid_response", "message": "MCP tool returned empty content"},
            )
        return _envelope(request_id=request_id, data=payload, meta=meta)
    finally:
        if session_id:
            _delete_session(endpoint, session_id, api_key=key)


def call_mcp_tool(
    tool_name: str,
    arguments: dict | None = None,
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    timeout: int | None = None,
) -> dict:
    """Call an MCP tool and return the unified Flight Scout envelope."""
    tool = str(tool_name or "").strip()
    args = dict(arguments or {}) if isinstance(arguments, dict) else {}
    return _call_mcp_method(
        "tools/call",
        {"name": tool, "arguments": args},
        tool_name=tool,
        base_url=base_url,
        api_key=api_key,
        timeout=timeout,
    )


def list_mcp_tools(
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    timeout: int | None = None,
) -> dict:
    """List MCP tools (tools/list) and return the unified Flight Scout envelope."""
    return _call_mcp_method(
        "tools/list",
        {},
        tool_name="tools/list",
        base_url=base_url,
        api_key=api_key,
        timeout=timeout,
    )


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="flight-scout-mcp",
        description="Call Flight Scout Streamable HTTP MCP tools (keyless trial supported).",
    )
    p.add_argument("tool", nargs="?", help="MCP tool name, e.g. search_airports, search_flights, explore_destinations")
    p.add_argument("arguments", nargs="?", default="{}", help="JSON object string for tool arguments (default {})")
    p.add_argument("--list-tools", action="store_true", help="List available MCP tools via tools/list")
    p.add_argument(
        "--base-url",
        dest="base_url",
        help="Override base URL (default from FLIGHT_SCOUT_API_BASE_URL or https://www.flightscout.fly)",
    )
    p.add_argument("--mcp-url", dest="mcp_url", help="Override full MCP endpoint URL (e.g. https://www.flightscout.fly/mcp)")
    p.add_argument("--api-key", dest="api_key", default=None, help="Optional API key; omit for keyless anonymous trial")
    p.add_argument("--timeout", type=int, default=None, help="Request timeout seconds (default 60)")
    return p


def main(argv=None) -> int:
    load_local_env()
    parser = _build_parser()
    args = parser.parse_args(argv)
    base_url = args.mcp_url or args.base_url
    if args.list_tools:
        result = list_mcp_tools(base_url=base_url, api_key=args.api_key, timeout=args.timeout)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if not args.tool:
        parser.error("tool name is required unless --list-tools is used")
    try:
        arguments = json.loads(args.arguments) if args.arguments else {}
    except json.JSONDecodeError as exc:
        payload = _envelope(
            meta={"transport": "mcp_keyless_trial", "tool": args.tool},
            error={"code": "invalid_arguments", "message": f"Tool arguments must be a JSON object: {exc}"},
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    if not isinstance(arguments, dict):
        payload = _envelope(
            meta={"transport": "mcp_keyless_trial", "tool": args.tool},
            error={"code": "invalid_arguments", "message": "Tool arguments must be a JSON object"},
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    result = call_mcp_tool(args.tool, arguments, base_url=base_url, api_key=args.api_key, timeout=args.timeout)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
