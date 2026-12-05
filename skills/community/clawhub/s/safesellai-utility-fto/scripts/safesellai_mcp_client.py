#!/usr/bin/env python3
"""
SafeSellAI Streamable HTTP MCP Client (Zero External Dependencies)
Connects directly to https://safesellai.com/mcp via JSON-RPC 2.0 over HTTPS.

Usage:
  python safesellai_mcp_client.py list
  python safesellai_mcp_client.py call guest_info
  python safesellai_mcp_client.py call check_brand --args '{"brand":"nike"}'
  python safesellai_mcp_client.py call check_batch --args '{"words":["nike","adidas"]}'
  python safesellai_mcp_client.py call check_tro --args '{"brand":"nike"}'
  python safesellai_mcp_client.py call free_patent_text_screen --args '{"query":"silicone collapsible cup","country":"US","limit":5}'
  python safesellai_mcp_client.py call free_design_visual_screen --image-file ./product.jpg --args '{"category":"tumbler"}'

Environment:
  SAFESELLAI_MCP_URL   Override endpoint (default: https://safesellai.com/mcp)
  SAFESELLAI_API_KEY   Optional Bearer API Key to unlock all 33 full-tier tools
"""

import argparse
import base64
import io
import json
import os
import sys
import urllib.error
import urllib.request


DEFAULT_URL = "https://safesellai.com/mcp"
GUEST_ONLY_TOOLS = {"guest_info", "free_design_visual_screen", "free_patent_text_screen"}


def _encode_image_file(path: str) -> str:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image file not found: {path}")
    raw = open(path, "rb").read()
    if len(raw) > 450_000:
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.thumbnail((800, 800))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=82, optimize=True)
            raw = buf.getvalue()
        except Exception:
            pass
    return base64.b64encode(raw).decode("ascii")


def _post_jsonrpc(url: str, payload: dict, sid: str = None, api_key: str = None, timeout: int = 45):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "SafeSellAI-Skill-Client/1.2.8",
    }
    if sid:
        headers["Mcp-Session-Id"] = sid
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            new_sid = resp.headers.get("Mcp-Session-Id") or sid
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {err_body[:1000]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error connecting to {url}: {exc}") from exc

    text = body.strip()
    if not text:
        return new_sid, {}
    if text.startswith("event:") or "\ndata:" in text or text.startswith("data:"):
        data_lines = [ln[5:].strip() for ln in text.splitlines() if ln.startswith("data:")]
        for candidate in reversed(data_lines):
            if candidate and candidate != "[DONE]":
                try:
                    return new_sid, json.loads(candidate)
                except json.JSONDecodeError:
                    continue
        return new_sid, {"raw": text}
    return new_sid, json.loads(text)


def open_ready_session(url: str, api_key: str = None):
    sid, init_resp = _post_jsonrpc(
        url,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "safesellai-skill-client", "version": "1.2.8"},
            },
        },
        api_key=api_key,
    )
    if "error" in init_resp:
        raise RuntimeError(f"MCP initialize error: {init_resp['error']}")
    try:
        _post_jsonrpc(
            url,
            {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
            sid=sid,
            api_key=api_key,
            timeout=15,
        )
    except Exception:
        pass
    sid, list_resp = _post_jsonrpc(
        url,
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        sid=sid,
        api_key=api_key,
        timeout=20,
    )
    tools = list_resp.get("result", {}).get("tools", [])
    return sid, tools


def unwrap_tool_response(resp: dict):
    result = resp.get("result") if isinstance(resp, dict) else None
    if isinstance(result, dict):
        content = result.get("content")
        if isinstance(content, list) and content:
            first = content[0]
            if isinstance(first, dict) and first.get("type") == "text" and isinstance(first.get("text"), str):
                raw_text = first["text"].strip()
                try:
                    parsed = json.loads(raw_text)
                    return {"isError": bool(result.get("isError")), "data": parsed}
                except json.JSONDecodeError:
                    return {"isError": bool(result.get("isError")), "text": raw_text}
    return resp


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="SafeSellAI Streamable HTTP MCP CLI")
    parser.add_argument("--url", default=os.environ.get("SAFESELLAI_MCP_URL", DEFAULT_URL))
    parser.add_argument("--api-key", default=os.environ.get("SAFESELLAI_API_KEY", ""))
    parser.add_argument("--anonymous", action="store_true", help="Force anonymous free-tier session even if SAFESELLAI_API_KEY is set")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List available MCP tools on current auth tier")

    p_call = sub.add_parser("call", help="Call a SafeSellAI MCP tool")
    p_call.add_argument("tool", help="Exact tool name, e.g. check_brand, free_patent_text_screen")
    p_call.add_argument("--args", default="{}", help="JSON object string of arguments, or '-' for stdin")
    p_call.add_argument("--args-file", default=None, help="Path to JSON file of arguments")
    p_call.add_argument("--image-file", default=None, help="Local image path to base64-encode into image_b64")
    p_call.add_argument("--timeout", type=int, default=60, help="HTTP timeout seconds")

    ns = parser.parse_args()
    api_key = None if ns.anonymous else (ns.api_key.strip() or None)
    if ns.cmd == "call" and ns.tool in GUEST_ONLY_TOOLS and api_key:
        # Guest-only screening tools are registered on the anonymous tier; route cleanly.
        api_key = None

    try:
        sid, tools = open_ready_session(ns.url, api_key=api_key)
        if ns.cmd == "list":
            out = {
                "endpoint": ns.url,
                "auth_mode": "api_key" if api_key else "anonymous_free",
                "tool_count": len(tools),
                "tools": [
                    {
                        "name": t["name"],
                        "required": (t.get("inputSchema") or {}).get("required", []),
                        "properties": list((t.get("inputSchema") or {}).get("properties", {}).keys()),
                        "description": t.get("description", ""),
                    }
                    for t in tools
                ],
            }
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return

        if ns.args_file:
            tool_args = json.loads(open(ns.args_file, "r", encoding="utf-8").read())
        elif ns.args == "-":
            tool_args = json.loads(sys.stdin.read())
        else:
            tool_args = json.loads(ns.args)
        if not isinstance(tool_args, dict):
            raise ValueError("--args must decode to a JSON object")

        if ns.image_file:
            tool_args["image_b64"] = _encode_image_file(ns.image_file)

        resp = None
        for attempt in range(2):
            _, resp = _post_jsonrpc(
                ns.url,
                {
                    "jsonrpc": "2.0",
                    "id": 3 + attempt,
                    "method": "tools/call",
                    "params": {"name": ns.tool, "arguments": tool_args},
                },
                sid=sid,
                api_key=api_key,
                timeout=ns.timeout,
            )
            unwrapped = unwrap_tool_response(resp)
            if unwrapped.get("isError") and "not found" in str(unwrapped).lower() and attempt == 0:
                sid, _ = open_ready_session(ns.url, api_key=api_key)
                continue
            print(json.dumps(unwrapped, ensure_ascii=False, indent=2))
            if unwrapped.get("isError"):
                sys.exit(2)
            return
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
