#!/usr/bin/env python3
"""PaperShield (定稿盾) zero-dependency Python 3 stdlib CLI.

Provides both zero-login public trials (`try-citations`, `try-aigc`) and
authenticated Streamable HTTP MCP workflows (`sample`, `quota`,
`verify-citations`, `check-text`, `check-docx`, `result`, `compare`,
`export-docx`) with strict client-side confidential-marker blocking and
0600 local token storage.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

CLI_VERSION = "1.2.0"
DEFAULT_BASE_URL = "https://paper.clip2md.cn"
MCP_PROTOCOL_VERSION = "2025-03-26"
USER_AGENT = f"papershield-clawhub-cli/{CLI_VERSION}"
HTTP_TIMEOUT_SECONDS = 35.0
MAX_DOCX_ZIP_ENTRIES = 10_000
MAX_DOCX_UNCOMPRESSED_BYTES = 30_000_000

CONFIDENTIAL_MARKER_RE = re.compile(r"(?:绝密|机密|秘密)\s*[★▲*]")
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_W_P_TAG = f"{_W_NS}p"
_W_T_TAG = f"{_W_NS}t"


class CliError(Exception):
    """Structured CLI error carrying exit code and machine-readable code."""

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
    """Validate PaperShield origin: HTTPS only, or loopback HTTP for local tests."""
    cleaned = (raw_url or "").strip().rstrip("/")
    if not cleaned:
        raise CliError("Base URL cannot be empty.", code="INVALID_BASE_URL", exit_code=2)
    parsed = urllib.parse.urlparse(cleaned)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise CliError(f"Invalid base URL host: {raw_url!r}", code="INVALID_BASE_URL", exit_code=2)
    if parsed.username is not None or parsed.password is not None:
        raise CliError("Base URL must not include embedded credentials.", code="INVALID_BASE_URL", exit_code=2)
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
            "Base URL must use https:// (http:// is allowed only for 127.0.0.1 / localhost / ::1).",
            code="INVALID_BASE_URL",
            exit_code=2,
        )
    try:
        port = parsed.port
    except ValueError as exc:
        raise CliError(f"Invalid port in base URL: {raw_url!r}", code="INVALID_BASE_URL", exit_code=2) from exc
    host_part = f"[{host}]" if ":" in host else host
    netloc = f"{host_part}:{port}" if port is not None else host_part
    return f"{scheme}://{netloc}"


def _validate_upload_target_url(upload_url: str, *, expected_base_url: str) -> str:
    """Ensure upload_put_url stays on the configured PaperShield origin."""
    parsed = urllib.parse.urlparse((upload_url or "").strip())
    base_parsed = urllib.parse.urlparse(expected_base_url)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if scheme != base_parsed.scheme or host != (base_parsed.hostname or "").lower():
        raise CliError(
            "Refusing to upload .docx to an unexpected host outside the configured PaperShield origin.",
            code="UNSAFE_UPLOAD_URL",
            exit_code=1,
        )
    if parsed.port != base_parsed.port:
        raise CliError(
            "Refusing to upload .docx to an unexpected port outside the configured PaperShield origin.",
            code="UNSAFE_UPLOAD_URL",
            exit_code=1,
        )
    if not parsed.path.startswith("/api/"):
        raise CliError(
            "Refusing to upload .docx to an unexpected upload slot path.",
            code="UNSAFE_UPLOAD_URL",
            exit_code=1,
        )
    return upload_url.strip()


def resolve_base_url(cli_base_url: str | None = None) -> str:
    candidate = cli_base_url or os.environ.get("PAPERSHIELD_BASE_URL") or DEFAULT_BASE_URL
    return _validate_base_url(candidate)


def get_config_dir() -> Path:
    custom = (os.environ.get("PAPERSHIELD_HOME") or "").strip()
    if custom:
        return Path(custom).expanduser()
    return Path.home() / ".papershield"


def get_credentials_path() -> Path:
    return get_config_dir() / "credentials.json"


def _mask_token(token: str) -> str:
    cleaned = token.strip()
    if len(cleaned) <= 8:
        return "****"
    prefix_len = min(8, max(4, len(cleaned) // 4))
    return f"{cleaned[:prefix_len]}****{cleaned[-4:]}"


def _enforce_private_permissions(path: Path, expected_mode: int) -> None:
    try:
        os.chmod(path, expected_mode)
    except OSError:
        # Windows ACL environments may ignore POSIX chmod bits.
        pass


def save_credentials(*, token: str, base_url: str) -> dict[str, Any]:
    cleaned = token.strip()
    if not cleaned:
        raise CliError("Token read from stdin is empty.", code="EMPTY_TOKEN", exit_code=2)
    if any(ch.isspace() or ord(ch) < 33 or ord(ch) > 126 for ch in cleaned):
        raise CliError(
            "Token must be a single-line printable ASCII string without whitespace.",
            code="INVALID_TOKEN",
            exit_code=2,
        )
    if not (8 <= len(cleaned) <= 512):
        raise CliError(
            "Token length is out of valid bounds (8..512 characters).",
            code="INVALID_TOKEN",
            exit_code=2,
        )

    cfg_dir = get_config_dir()
    cfg_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    _enforce_private_permissions(cfg_dir, 0o700)

    cred_path = get_credentials_path()
    payload = {
        "access_token": cleaned,
        "base_url": base_url,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    raw_bytes = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    fd, tmp_name = tempfile.mkstemp(prefix=".credentials.", suffix=".tmp", dir=str(cfg_dir))
    tmp_path = Path(tmp_name)
    try:
        _enforce_private_permissions(tmp_path, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw_bytes)
            fh.flush()
            os.fsync(fh.fileno())
        _enforce_private_permissions(tmp_path, 0o600)
        os.replace(tmp_path, cred_path)
        _enforce_private_permissions(cred_path, 0o600)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    return {
        "ok": True,
        "configured": True,
        "credentials_path": str(cred_path),
        "token_preview": _mask_token(cleaned),
        "base_url": base_url,
    }


def load_credentials(*, required: bool = True) -> dict[str, Any] | None:
    cred_path = get_credentials_path()
    if not cred_path.is_file():
        if required:
            raise CliError(
                "No PaperShield token configured. Generate a personal access token at "
                f"{resolve_base_url()}/app/ and pipe it via: "
                "printf '%s' \"$TOKEN\" | python3 scripts/papershield_cli.py auth set --token-stdin",
                code="AUTH_REQUIRED",
                exit_code=1,
            )
        return None

    try:
        st_mode = cred_path.stat().st_mode & 0o777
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
            exit_code=1,
        ) from exc

    token = str(data.get("access_token") or "").strip() if isinstance(data, dict) else ""
    if not token:
        if required:
            raise CliError(
                "Credentials file has no valid access_token. Re-run `auth set --token-stdin`.",
                code="AUTH_REQUIRED",
                exit_code=1,
            )
        return None
    return data


def detect_confidential_text(text: str) -> str | None:
    if not text:
        return None
    match = CONFIDENTIAL_MARKER_RE.search(text)
    return match.group(0) if match else None


def detect_confidential_docx(docx_bytes: bytes, *, filename: str = "") -> str | None:
    """Validate .docx archive safety and scan XML parts for confidential markers."""
    if filename:
        found = detect_confidential_text(filename)
        if found:
            return found

    try:
        with zipfile.ZipFile(io.BytesIO(docx_bytes), mode="r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_DOCX_ZIP_ENTRIES:
                raise CliError("DOCX archive exceeds safe entry limit.", code="INVALID_DOCX", exit_code=2)
            names: dict[str, zipfile.ZipInfo] = {}
            for info in infos:
                norm = info.filename.replace("\\", "/")
                if norm.startswith("/") or ".." in norm.split("/"):
                    raise CliError("DOCX archive contains unsafe entry paths.", code="INVALID_DOCX", exit_code=2)
                names[norm] = info
            if "word/document.xml" not in names:
                raise CliError("File is not a valid .docx document (missing word/document.xml).", code="INVALID_DOCX", exit_code=2)

            xml_targets = [
                name
                for name in names
                if name == "word/document.xml"
                or (name.startswith("word/header") and name.endswith(".xml"))
                or (name.startswith("word/footer") and name.endswith(".xml"))
            ]
            xml_targets.sort(key=lambda n: (0 if n == "word/document.xml" else 1, n))

            total_read = 0
            for target in xml_targets:
                info = names[target]
                total_read += max(0, info.file_size)
                if total_read > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise CliError(
                        "DOCX XML content exceeds safe uncompressed size limit.",
                        code="INVALID_DOCX",
                        exit_code=2,
                    )
                xml_raw = zf.read(info)
                if len(xml_raw) > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise CliError(
                        "DOCX XML content exceeds safe uncompressed size limit.",
                        code="INVALID_DOCX",
                        exit_code=2,
                    )
                try:
                    root = ET.fromstring(xml_raw)
                except ET.ParseError:
                    found_raw = detect_confidential_text(xml_raw.decode("utf-8", errors="ignore"))
                    if found_raw:
                        return found_raw
                    continue

                for p_el in root.iter(_W_P_TAG):
                    para_text = "".join((t_el.text or "") for t_el in p_el.iter(_W_T_TAG))
                    found = detect_confidential_text(para_text)
                    if found:
                        return found
                full_text = "".join(root.itertext())
                found_full = detect_confidential_text(full_text)
                if found_full:
                    return found_full
    except CliError:
        raise
    except zipfile.BadZipFile as exc:
        raise CliError("Input file is not a valid .docx (ZIP) archive.", code="INVALID_DOCX", exit_code=2) from exc

    return None


def _guard_confidential_text(*texts: str) -> None:
    for text in texts:
        marker = detect_confidential_text(text)
        if marker:
            raise CliError(
                f"Blocked locally before network upload: confidential classification marker ({marker}) detected. "
                "Confidential documents must never be uploaded to cloud services.",
                code="CONFIDENTIAL_DOC_BLOCKED",
                exit_code=2,
                details={"marker": marker},
            )


def _read_text_or_file(text: str | None, file_path: str | None, *, label: str) -> str:
    if text is not None and file_path is not None:
        raise CliError(f"Specify either --text or --file for {label}, not both.", code="INVALID_ARGUMENT", exit_code=2)
    if file_path is not None:
        p = Path(file_path).expanduser()
        if not p.is_file():
            raise CliError(f"Input file not found: {p}", code="FILE_NOT_FOUND", exit_code=2)
        return p.read_text(encoding="utf-8")
    if text is not None:
        return text
    raise CliError(f"Provide --text or --file for {label}.", code="INVALID_ARGUMENT", exit_code=2)


def _split_citations(raw_text: str) -> list[str]:
    lines = [re.sub(r"\s+", " ", ln.strip()) for ln in raw_text.splitlines()]
    items = [ln for ln in lines if ln]
    if not items:
        raise CliError("Citation input is empty; provide at least 1 reference.", code="EMPTY_CITATIONS", exit_code=2)
    return items


def _http_request(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: float = HTTP_TIMEOUT_SECONDS,
) -> tuple[int, dict[str, str], bytes]:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url=url, data=body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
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


def _parse_json_or_sse(content_type: str, raw_body: bytes, *, expected_id: int | str | None = None) -> dict[str, Any]:
    ct = (content_type or "").lower()
    text = raw_body.decode("utf-8", errors="replace").strip()
    if not text:
        raise CliError("Empty response body from PaperShield server.", code="EMPTY_RESPONSE", exit_code=1)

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
            raise CliError("No valid JSON-RPC payload found in SSE stream.", code="INVALID_SSE_RESPONSE", exit_code=1)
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


def _extract_mcp_tool_payload(rpc_body: dict[str, Any]) -> dict[str, Any]:
    if "error" in rpc_body and rpc_body["error"] is not None:
        err = rpc_body["error"]
        msg = err.get("message") if isinstance(err, dict) else str(err)
        raise CliError(f"MCP JSON-RPC error: {msg}", code="MCP_RPC_ERROR", exit_code=1)

    result = rpc_body.get("result")
    if not isinstance(result, dict):
        raise CliError("Unexpected MCP response: missing result object.", code="MCP_BAD_RESULT", exit_code=1)

    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        return structured

    content = result.get("content")
    if isinstance(content, list):
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str):
                raw_text = item["text"].strip()
                try:
                    parsed = json.loads(raw_text)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    if result.get("isError"):
                        return {"ok": False, "code": "MCP_TOOL_ERROR", "error": raw_text}
                    return {"ok": True, "text": raw_text}

    if result.get("isError"):
        return {"ok": False, "code": "MCP_TOOL_ERROR", "error": "MCP tool returned an error without text."}
    return {"ok": True, "result": result}


def _mcp_post(
    base_url: str,
    token: str,
    payload: dict[str, Any],
    *,
    session_id: str | None = None,
) -> tuple[int, dict[str, str], bytes]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    return _http_request(
        "POST",
        f"{base_url}/mcp",
        headers=headers,
        body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )


def _call_mcp_tool(
    base_url: str,
    token: str,
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """Call a PaperShield MCP tool over Streamable HTTP (JSON or SSE, stateless or stateful)."""
    req_id = f"ps-{uuid.uuid4().hex[:12]}"
    call_payload = {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    status, resp_headers, raw_body = _mcp_post(base_url, token, call_payload)

    # Automatic Streamable HTTP session handshake fallback if server requires Mcp-Session-Id
    if status == 400 and b"session" in raw_body.lower():
        init_payload = {
            "jsonrpc": "2.0",
            "id": f"init-{uuid.uuid4().hex[:8]}",
            "method": "initialize",
            "params": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "papershield-cli", "version": CLI_VERSION},
            },
        }
        init_status, init_headers, init_body = _mcp_post(base_url, token, init_payload)
        if init_status != 200:
            raise CliError(
                f"MCP session initialization failed (HTTP {init_status}).",
                code="MCP_INIT_FAILED",
                exit_code=1,
            )
        _ = init_body
        session_id = init_headers.get("mcp-session-id")
        if session_id:
            _mcp_post(
                base_url,
                token,
                {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
                session_id=session_id,
            )
            status, resp_headers, raw_body = _mcp_post(
                base_url, token, call_payload, session_id=session_id
            )

    if status == 401:
        raise CliError(
            "Authentication rejected by PaperShield (HTTP 401). Please refresh your personal access token via `auth set --token-stdin`.",
            code="UNAUTHORIZED",
            exit_code=1,
        )
    if status < 200 or status >= 300:
        detail = raw_body.decode("utf-8", errors="replace").strip()[:300]
        raise CliError(
            f"MCP request failed (HTTP {status}): {detail}",
            code="HTTP_ERROR",
            exit_code=1,
        )

    rpc_body = _parse_json_or_sse(resp_headers.get("content-type", ""), raw_body, expected_id=req_id)
    return _extract_mcp_tool_payload(rpc_body)


def _post_public_json(base_url: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
    status, resp_headers, raw_body = _http_request(
        "POST",
        f"{base_url}{path}",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        body=json.dumps(body, ensure_ascii=False).encode("utf-8"),
    )
    parsed = _parse_json_or_sse(resp_headers.get("content-type", ""), raw_body)
    if status < 200 or status >= 300:
        parsed.setdefault("ok", False)
        parsed.setdefault("http_status", status)
    return parsed


def _require_token_and_base(args: argparse.Namespace) -> tuple[str, str]:
    creds = load_credentials(required=True)
    assert creds is not None
    token = str(creds["access_token"]).strip()
    if args.base_url:
        base_url = _validate_base_url(args.base_url)
    elif os.environ.get("PAPERSHIELD_BASE_URL"):
        base_url = _validate_base_url(os.environ["PAPERSHIELD_BASE_URL"])
    elif creds.get("base_url"):
        base_url = _validate_base_url(str(creds["base_url"]))
    else:
        base_url = resolve_base_url(None)
    return base_url, token


def _cmd_auth_set(args: argparse.Namespace) -> dict[str, Any]:
    if not args.token_stdin:
        raise CliError(
            "For security, tokens are accepted only via stdin: pass `--token-stdin`.",
            code="TOKEN_STDIN_REQUIRED",
            exit_code=2,
        )
    raw_token = sys.stdin.read()
    base_url = resolve_base_url(args.base_url)
    return save_credentials(token=raw_token, base_url=base_url)


def _cmd_auth_status(args: argparse.Namespace) -> dict[str, Any]:
    _ = args
    cred_path = get_credentials_path()
    creds = load_credentials(required=False)
    if creds is None:
        return {
            "ok": True,
            "configured": False,
            "credentials_path": str(cred_path),
            "base_url": resolve_base_url(args.base_url),
        }
    mode_octal = None
    try:
        mode_octal = oct(cred_path.stat().st_mode & 0o777)
    except OSError:
        pass
    return {
        "ok": True,
        "configured": True,
        "credentials_path": str(cred_path),
        "token_preview": _mask_token(str(creds["access_token"])),
        "base_url": str(creds.get("base_url") or resolve_base_url(args.base_url)),
        "updated_at": creds.get("updated_at"),
        "mode_octal": mode_octal,
    }


def _cmd_auth_clear(args: argparse.Namespace) -> dict[str, Any]:
    _ = args
    cred_path = get_credentials_path()
    existed = cred_path.is_file()
    if existed:
        cred_path.unlink(missing_ok=True)
    return {
        "ok": True,
        "cleared": existed,
        "credentials_path": str(cred_path),
    }


def _cmd_try_citations(args: argparse.Namespace) -> dict[str, Any]:
    raw_text = _read_text_or_file(args.text, args.file, label="try-citations")
    _guard_confidential_text(raw_text)
    citations = _split_citations(raw_text)
    base_url = resolve_base_url(args.base_url)
    return _post_public_json(
        base_url,
        "/api/public/citations/try",
        {"citations": citations, "style": args.style},
    )


def _cmd_try_aigc(args: argparse.Namespace) -> dict[str, Any]:
    raw_text = _read_text_or_file(args.text, args.file, label="try-aigc")
    _guard_confidential_text(raw_text)
    if not raw_text.strip():
        raise CliError("Input text cannot be empty.", code="EMPTY_TEXT", exit_code=2)
    base_url = resolve_base_url(args.base_url)
    return _post_public_json(base_url, "/api/public/aigc/try", {"text": raw_text})


def _cmd_sample(args: argparse.Namespace) -> dict[str, Any]:
    base_url, token = _require_token_and_base(args)
    return _call_mcp_tool(
        base_url,
        token,
        "submit_paper_check",
        {
            "use_official_sample": True,
            "doc_type": args.doc_type,
        },
    )


def _cmd_quota(args: argparse.Namespace) -> dict[str, Any]:
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {"confirm_upgrade": False}
    if args.project_id:
        tool_args["project_id"] = args.project_id
    return _call_mcp_tool(base_url, token, "get_project_quota_and_bind_info", tool_args)


def _cmd_verify_citations(args: argparse.Namespace) -> dict[str, Any]:
    raw_text = _read_text_or_file(args.text, args.file, label="verify-citations")
    _guard_confidential_text(raw_text)
    citations = _split_citations(raw_text)
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {
        "citations": citations,
        "style": args.style,
        "scope": args.scope,
    }
    if args.project_id:
        tool_args["project_id"] = args.project_id
    return _call_mcp_tool(base_url, token, "verify_citations_batch", tool_args)


def _cmd_check_text(args: argparse.Namespace) -> dict[str, Any]:
    raw_text = _read_text_or_file(args.text, args.file, label="check-text")
    _guard_confidential_text(raw_text, args.title or "")
    if not raw_text.strip():
        raise CliError("Input text cannot be empty.", code="EMPTY_TEXT", exit_code=2)
    base_url, token = _require_token_and_base(args)
    idempotency_key = (args.idempotency_key or "").strip() or f"chk_{uuid.uuid4().hex}"
    tool_args: dict[str, Any] = {
        "raw_text": raw_text,
        "doc_type": args.doc_type,
        "scope": args.scope,
        "idempotency_key": idempotency_key,
        "wait_seconds": max(0, min(int(args.wait_seconds), 20)),
    }
    if args.title:
        tool_args["title"] = args.title
    if args.project_id:
        tool_args["project_id"] = args.project_id
    return _call_mcp_tool(base_url, token, "submit_paper_check", tool_args)


def _cmd_check_docx(args: argparse.Namespace) -> dict[str, Any]:
    docx_path = Path(args.docx).expanduser()
    if not docx_path.is_file():
        raise CliError(f"DOCX file not found: {docx_path}", code="FILE_NOT_FOUND", exit_code=2)
    docx_bytes = docx_path.read_bytes()

    _guard_confidential_text(args.title or "", docx_path.name)
    marker = detect_confidential_docx(docx_bytes, filename=docx_path.name)
    if marker:
        raise CliError(
            f"Blocked locally before network upload: confidential classification marker ({marker}) found in {docx_path.name}. "
            "Confidential documents must never be uploaded to cloud services.",
            code="CONFIDENTIAL_DOC_BLOCKED",
            exit_code=2,
            details={"marker": marker},
        )

    base_url, token = _require_token_and_base(args)
    slot_args: dict[str, Any] = {"filename": docx_path.name}
    if args.project_id:
        slot_args["project_id"] = args.project_id
    slot_resp = _call_mcp_tool(base_url, token, "create_docx_upload_slot", slot_args)
    if not slot_resp.get("ok"):
        return slot_resp

    slot_token = str(slot_resp.get("upload_slot_token") or "").strip()
    upload_url = str(slot_resp.get("upload_put_url") or slot_resp.get("upload_url") or "").strip()
    if not slot_token or not upload_url:
        raise CliError(
            "Upload slot response missing upload_slot_token or upload_put_url.",
            code="INVALID_SLOT_RESPONSE",
            exit_code=1,
        )
    safe_upload_url = _validate_upload_target_url(upload_url, expected_base_url=base_url)

    put_status, _put_headers, put_body = _http_request(
        "PUT",
        safe_upload_url,
        headers={
            "Content-Type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "Content-Length": str(len(docx_bytes)),
        },
        body=docx_bytes,
    )
    if put_status < 200 or put_status >= 300:
        detail = put_body.decode("utf-8", errors="replace").strip()[:300]
        raise CliError(
            f"DOCX upload PUT failed (HTTP {put_status}): {detail}",
            code="UPLOAD_PUT_FAILED",
            exit_code=1,
        )

    submit_args: dict[str, Any] = {
        "upload_slot_token": slot_token,
        "filename": docx_path.name,
        "doc_type": args.doc_type,
        "scope": args.scope,
        "wait_seconds": max(0, min(int(args.wait_seconds), 20)),
    }
    if args.title:
        submit_args["title"] = args.title
    if args.project_id:
        submit_args["project_id"] = args.project_id
    idem_key = (args.idempotency_key or "").strip() or str(
        slot_resp.get("recommended_idempotency_key") or ""
    ).strip()
    if idem_key:
        submit_args["idempotency_key"] = idem_key
    return _call_mcp_tool(base_url, token, "submit_paper_check", submit_args)


def _cmd_result(args: argparse.Namespace) -> dict[str, Any]:
    if not args.run_id and not args.report_token:
        raise CliError("Provide --run-id or --report-token.", code="INVALID_ARGUMENT", exit_code=2)
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {
        "wait_seconds": max(0, min(int(args.wait_seconds), 20)),
        "risk_filter": args.risk_filter,
        "include_citations": not args.no_citations,
    }
    if args.run_id:
        tool_args["run_id"] = args.run_id
    if args.report_token:
        tool_args["report_token"] = args.report_token
    return _call_mcp_tool(base_url, token, "get_check_result", tool_args)


def _cmd_compare(args: argparse.Namespace) -> dict[str, Any]:
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {"project_id": args.project_id}
    if args.base_run_id:
        tool_args["base_run_id"] = args.base_run_id
    if args.target_run_id:
        tool_args["target_run_id"] = args.target_run_id
    if args.prev_version:
        tool_args["prev_version_no"] = args.prev_version
    if args.curr_version:
        tool_args["curr_version_no"] = args.curr_version
    return _call_mcp_tool(base_url, token, "compare_recheck", tool_args)


def _cmd_export_docx(args: argparse.Namespace) -> dict[str, Any]:
    base_url, token = _require_token_and_base(args)
    tool_args: dict[str, Any] = {
        "run_id": args.run_id,
        "enable_polish": bool(args.enable_polish),
        "wait_seconds": max(1, min(int(args.wait_seconds), 20)),
    }
    if args.profile:
        tool_args["typeset_profile"] = args.profile
    return _call_mcp_tool(base_url, token, "format_and_export_docx", tool_args)


def _print_human_output(command: str, payload: dict[str, Any]) -> None:
    if payload.get("ok") is False:
        code = payload.get("code") or "ERROR"
        err = payload.get("error") or payload.get("message") or "Request failed"
        print(f"[{code}] {err}", file=sys.stderr)
        return

    if command == "auth:set":
        print(f"Saved PaperShield credentials to {payload['credentials_path']} (token: {payload['token_preview']})")
    elif command == "auth:status":
        if payload.get("configured"):
            print(
                f"Configured: yes | token: {payload['token_preview']} | "
                f"base_url: {payload['base_url']} | path: {payload['credentials_path']}"
            )
        else:
            print(f"Configured: no | path: {payload['credentials_path']}")
    elif command == "auth:clear":
        print(f"Cleared credentials at {payload['credentials_path']}" if payload.get("cleared") else "No credentials file found.")
    elif command == "quota":
        credits_map = payload.get("credits") or {}
        print(f"Account: {payload.get('account_label', '-')}")
        print(
            f"Credits: free={credits_map.get('free_check', payload.get('free_check_credits', 0))}, "
            f"full={credits_map.get('full_check', payload.get('full_check_credits', 0))}, "
            f"pro_format={credits_map.get('pro_format', payload.get('pro_format_credits', 0))}"
        )
    elif command in ("sample", "check-text", "check-docx", "result"):
        print(f"Run ID: {payload.get('run_id', '-')} | Status: {payload.get('status', '-')} ({payload.get('progress_pct', 0)}%)")
        if payload.get("project_id"):
            print(f"Project ID: {payload['project_id']} (v{payload.get('version_no', 1)})")
        if payload.get("report_url"):
            print(f"Report URL: {payload['report_url']}")
        summary = (payload.get("result") or {}).get("summary") if isinstance(payload.get("result"), dict) else None
        if isinstance(summary, dict):
            print(
                f"Summary: ai_ratio={summary.get('overall_ai_ratio')}, "
                f"high_risk={summary.get('high_ai_risk_paragraphs')}, "
                f"citation_conflicts={summary.get('conflict_citations')}, "
                f"format_issues={summary.get('format_issues_count')}"
            )
    elif command == "compare":
        print(
            f"Project {payload.get('project_id')}: v{payload.get('prev_version_no')} -> v{payload.get('curr_version_no')} | "
            f"ai_ratio {payload.get('overall_ai_ratio_before')} -> {payload.get('overall_ai_ratio_after')} "
            f"(delta {payload.get('overall_ai_ratio_delta')})"
        )
        if payload.get("report_url"):
            print(f"Report URL: {payload['report_url']}")
    elif command == "export-docx":
        print(f"Export Job: {payload.get('job_id', '-')} | Status: {payload.get('status', '-')}")
        if payload.get("clean_docx_export_url"):
            print(f"Clean DOCX: {payload['clean_docx_export_url']}")
        if payload.get("tracked_docx_export_url"):
            print(f"Tracked DOCX: {payload['tracked_docx_export_url']}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON.")
    common.add_argument(
        "--base-url",
        default=argparse.SUPPRESS,
        help=f"Override PaperShield origin (default: {DEFAULT_BASE_URL} or PAPERSHIELD_BASE_URL).",
    )

    parser = argparse.ArgumentParser(
        prog="papershield_cli.py",
        description="PaperShield (定稿盾) CLI for zero-login academic trials and authenticated MCP workflows.",
        parents=[common],
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {CLI_VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # auth
    auth_parser = subparsers.add_parser("auth", help="Manage 0600 local PaperShield credentials.", parents=[common])
    auth_sub = auth_parser.add_subparsers(dest="auth_action", required=True)

    auth_set = auth_sub.add_parser("set", help="Store token read from stdin with 0600 permissions.", parents=[common])
    auth_set.add_argument(
        "--token-stdin",
        action="store_true",
        default=False,
        help="Read personal access token from stdin (required; tokens are never accepted on argv).",
    )

    auth_sub.add_parser("status", help="Show masked local credential status.", parents=[common])
    auth_sub.add_parser("clear", help="Remove local credential file.", parents=[common])

    # try-citations (zero-login)
    try_cit = subparsers.add_parser(
        "try-citations",
        help="Zero-login trial: verify up to 2 references via /api/public/citations/try.",
        parents=[common],
    )
    try_cit.add_argument("--text", default=None, help="Reference text (one citation per line).")
    try_cit.add_argument("--file", default=None, help="UTF-8 text file containing references (one per line).")
    try_cit.add_argument("--style", choices=("gbt7714", "apa"), default="gbt7714", help="Citation format style.")

    # try-aigc (zero-login)
    try_aigc = subparsers.add_parser(
        "try-aigc",
        help="Zero-login trial: screen a non-confidential paragraph via /api/public/aigc/try.",
        parents=[common],
    )
    try_aigc.add_argument("--text", default=None, help="Non-confidential paragraph text to screen.")
    try_aigc.add_argument("--file", default=None, help="UTF-8 text file to screen.")

    # sample
    sample_p = subparsers.add_parser(
        "sample",
        help="Run 0-quota official academic sample rehearsal via MCP.",
        parents=[common],
    )
    sample_p.add_argument("--doc-type", choices=("thesis", "gov_doc"), default="thesis")

    # quota
    quota_p = subparsers.add_parser(
        "quota",
        help="Read account balance, fair-use bounds, and transparent pricing via MCP.",
        parents=[common],
    )
    quota_p.add_argument("--project-id", default="", help="Optional project ID to inspect.")

    # verify-citations
    ver_cit = subparsers.add_parser(
        "verify-citations",
        help="Verify references via authenticated MCP verify_citations_batch.",
        parents=[common],
    )
    ver_cit.add_argument("--text", default=None, help="Reference text (one citation per line).")
    ver_cit.add_argument("--file", default=None, help="UTF-8 text file containing references.")
    ver_cit.add_argument("--style", choices=("gbt7714", "apa"), default="gbt7714")
    ver_cit.add_argument("--scope", choices=("preview", "full"), default="preview")
    ver_cit.add_argument("--project-id", default="", help="Optional unlocked project ID.")

    # check-text
    chk_txt = subparsers.add_parser(
        "check-text",
        help="Submit non-confidential plain text for MCP check.",
        parents=[common],
    )
    chk_txt.add_argument("--text", default=None, help="Non-confidential manuscript text.")
    chk_txt.add_argument("--file", default=None, help="UTF-8 text file containing manuscript text.")
    chk_txt.add_argument("--title", default="", help="Optional project/manuscript title.")
    chk_txt.add_argument("--doc-type", choices=("thesis", "gov_doc"), default="thesis")
    chk_txt.add_argument("--scope", choices=("preview", "full"), default="preview")
    chk_txt.add_argument("--project-id", default="", help="Existing project ID for v2+ recheck.")
    chk_txt.add_argument("--idempotency-key", default="", help="Idempotency key (auto-generated if omitted).")
    chk_txt.add_argument("--wait-seconds", type=int, default=12, help="Sync wait seconds (0..20).")

    # check-docx
    chk_docx = subparsers.add_parser(
        "check-docx",
        help="Upload a local non-confidential .docx via binary upload slot and run MCP check.",
        parents=[common],
    )
    chk_docx.add_argument("--docx", required=True, help="Path to local non-confidential .docx file.")
    chk_docx.add_argument("--title", default="", help="Optional project/manuscript title.")
    chk_docx.add_argument("--doc-type", choices=("thesis", "gov_doc"), default="thesis")
    chk_docx.add_argument("--scope", choices=("preview", "full"), default="preview")
    chk_docx.add_argument("--project-id", default="", help="Existing project ID for v2+ recheck.")
    chk_docx.add_argument("--idempotency-key", default="", help="Optional custom idempotency key.")
    chk_docx.add_argument("--wait-seconds", type=int, default=12, help="Sync wait seconds (0..20).")

    # result
    res_p = subparsers.add_parser(
        "result",
        help="Poll or fetch structured check results via MCP get_check_result.",
        parents=[common],
    )
    res_p.add_argument("--run-id", default="", help="Check run ID.")
    res_p.add_argument("--report-token", default="", help="Report token (alternative to --run-id).")
    res_p.add_argument("--wait-seconds", type=int, default=15, help="Long-poll wait seconds (0..20).")
    res_p.add_argument(
        "--risk-filter",
        choices=("all", "medium_and_high", "high_only"),
        default="all",
    )
    res_p.add_argument("--no-citations", action="store_true", default=False)

    # compare
    cmp_p = subparsers.add_parser(
        "compare",
        help="Compare v1 vs v2+ recheck deltas for a project via MCP compare_recheck.",
        parents=[common],
    )
    cmp_p.add_argument("--project-id", required=True, help="Project ID.")
    cmp_p.add_argument("--base-run-id", default="", help="Optional base run ID (v1).")
    cmp_p.add_argument("--target-run-id", default="", help="Optional target run ID (v2).")
    cmp_p.add_argument("--prev-version", type=int, default=0, help="Optional base version number.")
    cmp_p.add_argument("--curr-version", type=int, default=0, help="Optional target version number.")

    # export-docx
    exp_p = subparsers.add_parser(
        "export-docx",
        help="Export formula-safe GB/T clean and Track-Changes .docx via MCP format_and_export_docx.",
        parents=[common],
    )
    exp_p.add_argument("--run-id", required=True, help="Succeeded check run ID.")
    exp_p.add_argument(
        "--profile",
        choices=("GB_T_7713_2_2022", "GB_T_9704_2012"),
        default="GB_T_7713_2_2022",
        help="Target national typesetting profile.",
    )
    exp_p.add_argument(
        "--enable-polish",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Enable protected academic polish (produces Word Track Changes revisions).",
    )
    exp_p.add_argument("--wait-seconds", type=int, default=20, help="Wait seconds (1..20).")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "json"):
        args.json = False
    if not hasattr(args, "base_url"):
        args.base_url = None

    command_key = args.command
    if args.command == "auth":
        command_key = f"auth:{args.auth_action}"

    dispatch = {
        "auth:set": _cmd_auth_set,
        "auth:status": _cmd_auth_status,
        "auth:clear": _cmd_auth_clear,
        "try-citations": _cmd_try_citations,
        "try-aigc": _cmd_try_aigc,
        "sample": _cmd_sample,
        "quota": _cmd_quota,
        "verify-citations": _cmd_verify_citations,
        "check-text": _cmd_check_text,
        "check-docx": _cmd_check_docx,
        "result": _cmd_result,
        "compare": _cmd_compare,
        "export-docx": _cmd_export_docx,
    }

    try:
        payload = dispatch[command_key](args)
    except CliError as exc:
        err_payload: dict[str, Any] = {
            "ok": False,
            "code": exc.code,
            "error": exc.message,
            **exc.details,
        }
        if args.json:
            print(json.dumps(err_payload, ensure_ascii=False))
        else:
            print(f"[{exc.code}] {exc.message}", file=sys.stderr)
        return exc.exit_code

    if args.json:
        print(json.dumps(payload, ensure_ascii=False))
    else:
        _print_human_output(command_key, payload)

    return 0 if payload.get("ok", True) is not False else 1


if __name__ == "__main__":
    sys.exit(main())
