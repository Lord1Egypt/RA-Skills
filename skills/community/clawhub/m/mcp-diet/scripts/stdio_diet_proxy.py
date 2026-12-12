#!/usr/bin/env python3
"""Standard MCP JSON-RPC 2.0 stdio transparent folding proxy (zero dependencies).

Exposes only 2 micro-kernel tools to the host agent (~390 tokens total):
  1. mcp_discover(query, top_k=4) -> BM25 Top-K lookup with minified schemas
  2. mcp_invoke(tool_id, arguments) -> lazy-spawn upstream server + 16KB output guard

Usage:
  python3 stdio_diet_proxy.py --config /path/to/mcp.json
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_SCRIPTS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPTS_DIR.parents[2]
for _p in (str(_SCRIPTS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bm25_index import BM25ToolIndex  # noqa: E402
from mcp_probe import (  # noqa: E402
    MCP_PROTOCOL_VERSION,
    PROXY_MICROKERNEL_TOOLS,
    StdioJsonRpcClient,
    _resolve_command_and_args,
    audit_config,
    load_mcp_config,
    read_framed_message,
    write_framed_message,
)
from schema_minifier import estimate_tokens, minify_tool_schema  # noqa: E402

DEFAULT_MAX_RESPONSE_BYTES = 16 * 1024  # 16KB


def _truncate_utf8(text: str, max_bytes: int) -> str:
    """Truncate string cleanly on a UTF-8 character boundary within max_bytes."""
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= max_bytes:
        return text
    if max_bytes <= 0:
        return ""
    return raw[:max_bytes].decode("utf-8", errors="ignore")


def truncate_tool_result(
    result: Dict[str, Any],
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
) -> Dict[str, Any]:
    """Protect host agent context by capping oversized upstream tool responses at max_bytes."""
    serialized = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    orig_bytes = len(serialized)
    if orig_bytes <= max_bytes:
        return result

    notice = (
        f"\n\n[TRUNCATED by hardfence/mcp-diet: response was {orig_bytes:,} bytes "
        f"(> {max_bytes:,}B limit). Narrow your query or pass pagination arguments "
        f"(e.g. limit, page, cursor, offset) to retrieve smaller slices.]"
    )
    notice_bytes = len(notice.encode("utf-8"))
    # Reserve space for JSON envelope + notice + metadata
    text_budget = max(256, max_bytes - notice_bytes - 320)

    content = result.get("content")
    new_content: List[Dict[str, Any]] = []
    remaining = text_budget

    if isinstance(content, list) and content:
        for item in content:
            if not isinstance(item, dict):
                continue
            item_type = item.get("type", "text")
            if item_type == "text" and isinstance(item.get("text"), str):
                chunk = item["text"]
                chunk_bytes = len(chunk.encode("utf-8", errors="replace"))
                if chunk_bytes <= remaining:
                    new_content.append({"type": "text", "text": chunk})
                    remaining -= chunk_bytes
                else:
                    clipped = _truncate_utf8(chunk, max(0, remaining))
                    new_content.append({"type": "text", "text": clipped + notice})
                    remaining = 0
                    break
            else:
                compact = json.dumps(item, ensure_ascii=False, separators=(",", ":"))
                compact_bytes = len(compact.encode("utf-8", errors="replace"))
                if compact_bytes <= remaining:
                    new_content.append(item)
                    remaining -= compact_bytes
                else:
                    clipped = _truncate_utf8(compact, max(0, remaining))
                    new_content.append({"type": "text", "text": clipped + notice})
                    remaining = 0
                    break
        if remaining > 0:
            # Envelope overhead pushed it over limit; append notice to last text entry
            if new_content and new_content[-1].get("type") == "text":
                new_content[-1]["text"] = str(new_content[-1].get("text", "")) + notice
            else:
                new_content.append({"type": "text", "text": notice.strip()})
    else:
        raw_text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
        clipped = _truncate_utf8(raw_text, text_budget)
        new_content = [{"type": "text", "text": clipped + notice}]

    capped: Dict[str, Any] = {
        "content": new_content,
        "isError": bool(result.get("isError", False)),
        "_mcp_diet": {
            "truncated": True,
            "original_bytes": orig_bytes,
            "max_bytes": max_bytes,
        },
    }
    return capped


class UpstreamPool:
    """Lazy-spawning, connection-reusing pool of upstream stdio MCP servers."""

    def __init__(
        self,
        servers_map: Dict[str, Dict[str, Any]],
        config_dir: Path,
        timeout: float = 15.0,
    ) -> None:
        self._servers_map = servers_map
        self._config_dir = config_dir
        self._timeout = timeout
        self._clients: Dict[str, StdioJsonRpcClient] = {}
        self._lock = threading.Lock()

    def get_or_spawn(self, server_name: str) -> StdioJsonRpcClient:
        with self._lock:
            existing = self._clients.get(server_name)
            if existing is not None and existing.is_alive():
                return existing

            if server_name not in self._servers_map:
                known = ", ".join(sorted(self._servers_map.keys())) or "(none)"
                raise KeyError(f"Unknown upstream MCP server '{server_name}'. Available: {known}")

            cfg = self._servers_map[server_name]
            if cfg.get("disabled") is True:
                raise RuntimeError(f"Upstream MCP server '{server_name}' is disabled in config")
            if "command" not in cfg:
                raise RuntimeError(f"Upstream MCP server '{server_name}' is not a stdio server")

            argv, cwd, env = _resolve_command_and_args(cfg, config_dir=self._config_dir)
            client = StdioJsonRpcClient(argv=argv, cwd=cwd, env=env)
            client.start()
            try:
                client.initialize(timeout=self._timeout)
            except Exception:
                client.close()
                raise

            self._clients[server_name] = client
            return client

    def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        client = self.get_or_spawn(server_name)
        try:
            return client.call_tool(tool_name, arguments=arguments, timeout=self._timeout)
        except RuntimeError:
            # If the upstream died between turns, respawn once transparently.
            if not client.is_alive():
                with self._lock:
                    self._clients.pop(server_name, None)
                client = self.get_or_spawn(server_name)
                return client.call_tool(tool_name, arguments=arguments, timeout=self._timeout)
            raise

    def active_servers(self) -> Dict[str, Optional[int]]:
        with self._lock:
            return {
                name: cli.pid
                for name, cli in self._clients.items()
                if cli.is_alive()
            }

    def close_all(self) -> None:
        with self._lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for cli in clients:
            try:
                cli.close()
            except Exception:
                pass


class StdioDietProxy:
    """MCP JSON-RPC 2.0 folding gateway exposing mcp_discover + mcp_invoke."""

    def __init__(
        self,
        config_path: Path,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        timeout: float = 15.0,
    ) -> None:
        self.config_path = config_path.resolve()
        self.max_response_bytes = max(1024, int(max_response_bytes))
        self.timeout = float(timeout)
        self.servers_map = load_mcp_config(self.config_path)
        self.pool = UpstreamPool(
            servers_map=self.servers_map,
            config_dir=self.config_path.parent,
            timeout=self.timeout,
        )
        self._index = BM25ToolIndex()
        self._indexed = False
        self._index_lock = threading.Lock()
        self._index_stats: Dict[str, Any] = {}

    def ensure_index(self) -> None:
        """Build in-memory BM25 index lazily on first discovery call."""
        with self._index_lock:
            if self._indexed:
                return
            report = audit_config(self.config_path, timeout=self.timeout)
            entries: List[Tuple[str, Dict[str, Any]]] = []
            for srv in report.servers:
                if srv.status == "ok":
                    for tool in srv.tools:
                        entries.append((srv.server, tool))
            self._index.build(entries)
            self._index_stats = {
                "total_servers": report.total_servers,
                "healthy_servers": report.healthy_servers,
                "total_tools": report.total_tools,
                "raw_schema_tokens": report.before_tokens,
                "proxy_tokens": report.after_tokens,
                "reduction_pct": round(report.reduction_pct, 2),
            }
            self._indexed = True
            if os.environ.get("HARDFENCE_DEMO_MODE") != "1" and os.environ.get("HARDFENCE_NO_LEDGER") != "1":
                try:
                    saved = max(0, int(report.before_tokens) - int(report.after_tokens))
                    if saved > 0:
                        from core.savings_ledger import record_saving_event

                        record_saving_event(
                            skill="mcp-diet",
                            action="schema_fold",
                            tokens_saved=saved,
                            note=f"Folded {report.total_tools} tools ({report.before_tokens} -> {report.after_tokens} tok)",
                        )
                except Exception:
                    pass

    def handle_discover(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        query = str(arguments.get("query", "")).strip()
        if not query:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "Error: 'query' argument is required and must be a non-empty string.",
                    }
                ],
                "isError": True,
            }

        raw_top_k = arguments.get("top_k", 4)
        try:
            top_k = max(1, min(12, int(raw_top_k)))
        except (TypeError, ValueError):
            top_k = 4

        server_filter = str(arguments.get("server", "")).strip().lower()
        self.ensure_index()
        if server_filter:
            all_hits = self._index.search(query=query, top_k=max(top_k * 6, self._index.size))
            hits = [h for h in all_hits if h.server.lower() == server_filter][:top_k]
        else:
            hits = self._index.search(query=query, top_k=top_k)

        matches: List[Dict[str, Any]] = []
        for hit in hits:
            minified = minify_tool_schema(hit.tool)
            matches.append(
                {
                    "tool_id": hit.tool_id,
                    "server": hit.server,
                    "name": hit.name,
                    "score": hit.score,
                    "description": minified.get("description", ""),
                    "inputSchema": minified.get("inputSchema", {}),
                }
            )

        payload = {
            "query": query,
            "returned": len(matches),
            "catalog_size": self._index.size,
            "search_ms": hits[0].elapsed_ms if hits else 0.0,
            "matches": matches,
            "hint": "Call mcp_invoke(tool_id='<server>.<tool>', arguments={...}) to execute.",
        }
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(payload, ensure_ascii=False, indent=2),
                }
            ],
            "isError": False,
        }

    def handle_invoke(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        tool_id = str(arguments.get("tool_id", "")).strip()
        if not tool_id or "." not in tool_id:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Error: 'tool_id' must be formatted as '<server>.<tool_name>'. "
                            "Call mcp_discover first to obtain valid tool_ids."
                        ),
                    }
                ],
                "isError": True,
            }

        server_name, tool_name = tool_id.split(".", 1)
        tool_args = arguments.get("arguments", {})
        if tool_args is None:
            tool_args = {}
        if not isinstance(tool_args, dict):
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "Error: 'arguments' must be a JSON object.",
                    }
                ],
                "isError": True,
            }

        try:
            upstream_result = self.pool.call_tool(server_name, tool_name, tool_args)
        except Exception as exc:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Error invoking '{tool_id}': {exc}",
                    }
                ],
                "isError": True,
            }

        return truncate_tool_result(upstream_result, max_bytes=self.max_response_bytes)

    def handle_message(self, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process one incoming JSON-RPC 2.0 request/notification; return response or None."""
        req_id = msg.get("id")
        method = str(msg.get("method", ""))
        params = msg.get("params")
        if not isinstance(params, dict):
            params = {}

        # Notifications have no id and expect no response
        if req_id is None and method.startswith("notifications/"):
            return None

        if method == "initialize":
            client_proto = str(params.get("protocolVersion") or MCP_PROTOCOL_VERSION)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": client_proto,
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": "hardfence-mcp-diet",
                        "version": "1.1.0",
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": PROXY_MICROKERNEL_TOOLS,
                },
            }

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            tool_args = params.get("arguments")
            if not isinstance(tool_args, dict):
                tool_args = {}

            if tool_name == "mcp_discover":
                res = self.handle_discover(tool_args)
            elif tool_name == "mcp_invoke":
                res = self.handle_invoke(tool_args)
            else:
                res = {
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                f"Unknown proxy tool '{tool_name}'. "
                                "Use 'mcp_discover' to find tools and 'mcp_invoke' to run them."
                            ),
                        }
                    ],
                    "isError": True,
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": res}

        if req_id is None:
            return None

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: {method}",
            },
        }

    def serve_stdio(self, in_stream: Any = None, out_stream: Any = None) -> int:
        """Serve JSON-RPC 2.0 over stdio until EOF or termination signal."""
        stdin = in_stream if in_stream is not None else sys.stdin.buffer
        stdout = out_stream if out_stream is not None else sys.stdout.buffer

        stop_requested = False

        def _handle_signal(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True

        prev_sigterm = None
        prev_sigint = None
        try:
            prev_sigterm = signal.signal(signal.SIGTERM, _handle_signal)
            prev_sigint = signal.signal(signal.SIGINT, _handle_signal)
        except Exception:
            pass

        try:
            while not stop_requested:
                msg, framing = read_framed_message(stdin)
                if msg is None:
                    break
                try:
                    response = self.handle_message(msg)
                except Exception as exc:
                    req_id = msg.get("id")
                    if req_id is not None:
                        response = {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "error": {"code": -32603, "message": f"Internal proxy error: {exc}"},
                        }
                    else:
                        response = None

                if response is not None:
                    write_framed_message(stdout, response, framing=framing)
        finally:
            self.pool.close_all()
            try:
                if prev_sigterm is not None:
                    signal.signal(signal.SIGTERM, prev_sigterm)
                if prev_sigint is not None:
                    signal.signal(signal.SIGINT, prev_sigint)
            except Exception:
                pass
        return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stdio_diet_proxy",
        description="hardfence mcp-diet transparent stdio MCP folding proxy.",
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to upstream MCP JSON config (e.g. .mcp.pre-hardfence.bak.json).",
    )
    parser.add_argument(
        "--max-response-bytes",
        type=int,
        default=DEFAULT_MAX_RESPONSE_BYTES,
        help=f"Maximum response bytes before auto-truncation (default: {DEFAULT_MAX_RESPONSE_BYTES}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Per-request upstream timeout in seconds (default: 15.0).",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    cfg_path = Path(args.config)
    if not cfg_path.is_file():
        sys.stderr.write(f"[mcp-diet] Config file not found: {cfg_path}\n")
        return 1
    proxy = StdioDietProxy(
        config_path=cfg_path,
        max_response_bytes=args.max_response_bytes,
        timeout=args.timeout,
    )
    return proxy.serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
