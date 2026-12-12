"""Stdio JSON-RPC 2.0 MCP config discovery, live probing, and token-tax auditing."""

from __future__ import annotations

import concurrent.futures
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from schema_minifier import (  # noqa: E402
    diagnose_schema_bloat,
    estimate_tokens,
    minify_tool_schema,
)

MCP_PROTOCOL_VERSION = "2024-11-05"
_CONTENT_LENGTH_RE = re.compile(rb"^content-length:\s*(\d+)\s*$", re.IGNORECASE)

# The 2 micro-kernel tools exposed by mcp-diet proxy (~390 tokens total).
PROXY_MICROKERNEL_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "mcp_discover",
        "description": (
            "Search all configured upstream MCP servers using fast local BM25 ranking "
            "and return Top-K matching tool_ids with minified parameter schemas. "
            "Always call this first before invoking an upstream tool."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Intent keywords or tool name fragments, e.g. "
                        "'create github pull request' or 'postgres explain sql query'."
                    ),
                },
                "top_k": {
                    "type": "integer",
                    "description": "Maximum number of matching tools to return (1-12).",
                    "default": 4,
                    "minimum": 1,
                    "maximum": 12,
                },
                "server": {
                    "type": "string",
                    "description": "Optional upstream server name filter (e.g. 'github', 'postgres').",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "mcp_invoke",
        "description": (
            "Lazily spawn or reuse the target upstream MCP server and execute a "
            "discovered tool by its exact 'server.tool_name' tool_id. Oversized "
            "responses above 16KB are automatically truncated with pagination hints."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "tool_id": {
                    "type": "string",
                    "description": (
                        "Qualified tool identifier returned by mcp_discover "
                        "(format: '<server>.<tool_name>')."
                    ),
                },
                "arguments": {
                    "type": "object",
                    "description": (
                        "JSON object of arguments matching the discovered tool's inputSchema "
                        "required fields and types."
                    ),
                    "additionalProperties": True,
                    "default": {},
                },
            },
            "required": ["tool_id"],
        },
    },
]


def read_framed_message(stream: Any) -> Tuple[Optional[Dict[str, Any]], str]:
    """Read one JSON-RPC message from a binary stream (supports NDJSON and Content-Length)."""
    while True:
        line = stream.readline()
        if not line:
            return None, "ndjson"
        stripped = line.strip()
        if not stripped:
            continue

        cl_match = _CONTENT_LENGTH_RE.match(stripped)
        if cl_match:
            content_length = int(cl_match.group(1))
            # Consume remaining headers until blank line
            while True:
                hdr = stream.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = stream.read(content_length)
            if not body:
                return None, "content-length"
            text = body.decode("utf-8", errors="replace")
            return json.loads(text), "content-length"

        # Default MCP stdio framing: single-line JSON (NDJSON)
        text = stripped.decode("utf-8", errors="replace")
        try:
            msg = json.loads(text)
            if isinstance(msg, dict):
                return msg, "ndjson"
        except json.JSONDecodeError:
            # Skip non-JSON banner lines emitted accidentally by noisy servers
            continue


def write_framed_message(stream: Any, payload: Dict[str, Any], framing: str = "ndjson") -> None:
    """Write one JSON-RPC message to a binary stream in NDJSON or Content-Length framing."""
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "content-length":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stream.write(header + raw)
    else:
        stream.write(raw + b"\n")
    stream.flush()


def _resolve_command_and_args(
    server_cfg: Dict[str, Any],
    config_dir: Optional[Path] = None,
) -> Tuple[List[str], Optional[str], Dict[str, str]]:
    """Build executable argv, cwd, and env for an MCP server entry."""
    cmd = str(server_cfg.get("command", "")).strip()
    if not cmd:
        raise ValueError("Missing 'command' in MCP server config")

    # Cross-platform safety: if config asks for python3/python, ensure executable resolves.
    if cmd in {"python3", "python"} and shutil.which(cmd) is None:
        cmd = sys.executable

    raw_args = server_cfg.get("args", [])
    if not isinstance(raw_args, list):
        raw_args = [str(raw_args)]

    resolved_args: List[str] = []
    base_dir = config_dir.resolve() if config_dir else Path.cwd().resolve()
    for arg in raw_args:
        s_arg = str(arg)
        if "${CONFIG_DIR}" in s_arg:
            s_arg = s_arg.replace("${CONFIG_DIR}", str(base_dir))
        elif s_arg.startswith("./") or s_arg.startswith("../"):
            candidate = (base_dir / s_arg).resolve()
            if candidate.exists():
                s_arg = str(candidate)
        resolved_args.append(s_arg)

    cwd_val = server_cfg.get("cwd")
    resolved_cwd: Optional[str] = None
    if isinstance(cwd_val, str) and cwd_val.strip():
        cwd_path = Path(cwd_val.replace("${CONFIG_DIR}", str(base_dir)))
        if not cwd_path.is_absolute():
            cwd_path = (base_dir / cwd_path).resolve()
        resolved_cwd = str(cwd_path)
    elif config_dir is not None:
        resolved_cwd = str(base_dir)

    env = os.environ.copy()
    extra_env = server_cfg.get("env")
    if isinstance(extra_env, dict):
        for k, v in extra_env.items():
            env[str(k)] = str(v)

    return [cmd, *resolved_args], resolved_cwd, env


class StdioJsonRpcClient:
    """Zero-dependency, timeout-protected stdio JSON-RPC 2.0 MCP client."""

    def __init__(
        self,
        argv: List[str],
        cwd: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        framing: str = "ndjson",
    ) -> None:
        self.argv = argv
        self.cwd = cwd
        self.env = env
        self.framing = framing
        self._proc: Optional[subprocess.Popen[bytes]] = None
        self._msg_queue: "queue.Queue[Optional[Dict[str, Any]]]" = queue.Queue()
        self._stderr_lines: List[str] = []
        self._next_id = 1
        self._lock = threading.Lock()
        self._reader_thread: Optional[threading.Thread] = None
        self._stderr_thread: Optional[threading.Thread] = None

    @property
    def pid(self) -> Optional[int]:
        return self._proc.pid if self._proc else None

    def is_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self) -> None:
        if self.is_alive():
            return
        self._msg_queue = queue.Queue()
        self._stderr_lines = []
        self._proc = subprocess.Popen(
            self.argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=self.cwd,
            env=self.env,
            bufsize=0,
        )
        self._reader_thread = threading.Thread(
            target=self._stdout_pump,
            name="mcp-stdout-pump",
            daemon=True,
        )
        self._stderr_thread = threading.Thread(
            target=self._stderr_pump,
            name="mcp-stderr-pump",
            daemon=True,
        )
        self._reader_thread.start()
        self._stderr_thread.start()

    def _stdout_pump(self) -> None:
        assert self._proc is not None and self._proc.stdout is not None
        try:
            while True:
                msg, detected_framing = read_framed_message(self._proc.stdout)
                if msg is None:
                    break
                if detected_framing:
                    self.framing = detected_framing
                self._msg_queue.put(msg)
        except Exception:
            pass
        finally:
            self._msg_queue.put(None)

    def _stderr_pump(self) -> None:
        assert self._proc is not None and self._proc.stderr is not None
        try:
            while True:
                line = self._proc.stderr.readline()
                if not line:
                    break
                if len(self._stderr_lines) < 40:
                    self._stderr_lines.append(line.decode("utf-8", errors="replace").rstrip())
        except Exception:
            pass

    def _send(self, payload: Dict[str, Any]) -> None:
        if not self.is_alive() or self._proc is None or self._proc.stdin is None:
            raise RuntimeError("Upstream MCP process is not running")
        write_framed_message(self._proc.stdin, payload, framing=self.framing)

    def notify(self, method: str, params: Optional[Dict[str, Any]] = None) -> None:
        msg: Dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self._send(msg)

    def request(
        self,
        method: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: float = 8.0,
    ) -> Dict[str, Any]:
        with self._lock:
            req_id = self._next_id
            self._next_id += 1
            payload: Dict[str, Any] = {
                "jsonrpc": "2.0",
                "id": req_id,
                "method": method,
                "params": params if params is not None else {},
            }
            self._send(payload)

            deadline = time.monotonic() + max(0.05, timeout)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"MCP request '{method}' timed out after {timeout:.1f}s")
                try:
                    msg = self._msg_queue.get(timeout=remaining)
                except queue.Empty:
                    raise TimeoutError(f"MCP request '{method}' timed out after {timeout:.1f}s")
                if msg is None:
                    stderr_hint = "; ".join(self._stderr_lines[-3:])
                    raise RuntimeError(
                        f"Upstream MCP exited before responding to '{method}'"
                        + (f" ({stderr_hint})" if stderr_hint else "")
                    )
                if msg.get("id") == req_id:
                    if "error" in msg and msg["error"] is not None:
                        err = msg["error"]
                        err_msg = err.get("message", str(err)) if isinstance(err, dict) else str(err)
                        raise RuntimeError(f"JSON-RPC error from '{method}': {err_msg}")
                    result = msg.get("result")
                    return result if isinstance(result, dict) else {"value": result}
                # Otherwise ignore interleaved server notifications / unrelated ids

    def initialize(self, timeout: float = 8.0) -> Dict[str, Any]:
        result = self.request(
            "initialize",
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "hardfence-mcp-diet", "version": "1.0.0"},
            },
            timeout=timeout,
        )
        self.notify("notifications/initialized", {})
        return result

    def list_tools(self, timeout: float = 8.0, max_pages: int = 20) -> List[Dict[str, Any]]:
        tools: List[Dict[str, Any]] = []
        cursor: Optional[str] = None
        for _ in range(max_pages):
            params: Dict[str, Any] = {}
            if cursor:
                params["cursor"] = cursor
            res = self.request("tools/list", params, timeout=timeout)
            page_tools = res.get("tools", [])
            if isinstance(page_tools, list):
                tools.extend([t for t in page_tools if isinstance(t, dict)])
            cursor = res.get("nextCursor")
            if not cursor:
                break
        return tools

    def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        timeout: float = 15.0,
    ) -> Dict[str, Any]:
        return self.request(
            "tools/call",
            {"name": tool_name, "arguments": arguments if isinstance(arguments, dict) else {}},
            timeout=timeout,
        )

    def close(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.close()
        except Exception:
            pass
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                    proc.wait(timeout=1.0)
                except Exception:
                    pass
        for pipe in (proc.stdout, proc.stderr):
            try:
                if pipe:
                    pipe.close()
            except Exception:
                pass


def discover_mcp_configs(cwd: Optional[Path] = None) -> List[Path]:
    """Auto-discover local MCP config files in standard Claude Code / Cursor paths."""
    base = (cwd or Path.cwd()).resolve()
    home = Path.home()
    candidates = [
        base / ".mcp.json",
        base / ".cursor" / "mcp.json",
        home / ".claude.json",
        home / ".cursor" / "mcp.json",
    ]
    found: List[Path] = []
    seen: set[str] = set()
    for path in candidates:
        try:
            resolved = path.resolve()
        except Exception:
            resolved = path
        key = str(resolved)
        if key not in seen and path.is_file():
            seen.add(key)
            found.append(path)
    return found


def load_mcp_config(config_path: Path) -> Dict[str, Dict[str, Any]]:
    """Load ``mcpServers`` map from a standard MCP JSON file or ~/.claude.json."""
    text = config_path.read_text(encoding="utf-8", errors="replace")
    data = json.loads(text)
    if not isinstance(data, dict):
        return {}

    servers: Dict[str, Dict[str, Any]] = {}
    top = data.get("mcpServers")
    if isinstance(top, dict):
        for name, cfg in top.items():
            if isinstance(cfg, dict):
                servers[str(name)] = cfg

    # ~/.claude.json may also nest per-project mcpServers under "projects"
    if not servers and isinstance(data.get("projects"), dict):
        for proj_cfg in data["projects"].values():
            if isinstance(proj_cfg, dict) and isinstance(proj_cfg.get("mcpServers"), dict):
                for name, cfg in proj_cfg["mcpServers"].items():
                    if isinstance(cfg, dict) and str(name) not in servers:
                        servers[str(name)] = cfg

    return servers


@dataclass
class ServerProbeResult:
    server: str
    status: str  # ok | timeout | error | skipped
    tool_count: int = 0
    raw_tokens: int = 0
    minified_tokens: int = 0
    diagnostics: List[str] = field(default_factory=list)
    latency_ms: float = 0.0
    error: str = ""
    tools: List[Dict[str, Any]] = field(default_factory=list)

    def to_summary_dict(self) -> Dict[str, Any]:
        return {
            "server": self.server,
            "status": self.status,
            "tool_count": self.tool_count,
            "raw_tokens": self.raw_tokens,
            "minified_tokens": self.minified_tokens,
            "diagnostics": list(self.diagnostics),
            "latency_ms": round(self.latency_ms, 1),
            "error": self.error,
        }


@dataclass
class AuditReport:
    config_path: str
    servers: List[ServerProbeResult]
    total_servers: int
    healthy_servers: int
    total_tools: int
    before_tokens: int
    after_tokens: int
    saved_tokens: int
    reduction_pct: float
    minified_catalog_tokens: int
    elapsed_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "config_path": self.config_path,
            "total_servers": self.total_servers,
            "healthy_servers": self.healthy_servers,
            "total_tools": self.total_tools,
            "before_tokens": self.before_tokens,
            "after_tokens": self.after_tokens,
            "saved_tokens": self.saved_tokens,
            "reduction_pct": round(self.reduction_pct, 2),
            "minified_catalog_tokens": self.minified_catalog_tokens,
            "savings_per_100_turns": self.saved_tokens * 100,
            "elapsed_ms": round(self.elapsed_ms, 1),
            "servers": [s.to_summary_dict() for s in self.servers],
        }


def probe_server(
    server_name: str,
    server_cfg: Dict[str, Any],
    config_dir: Optional[Path] = None,
    timeout: float = 8.0,
) -> ServerProbeResult:
    """Spawn an upstream stdio MCP server, run initialize + tools/list, and measure bloat."""
    t0 = time.perf_counter()

    if server_cfg.get("disabled") is True:
        return ServerProbeResult(
            server=server_name,
            status="skipped",
            diagnostics=["Disabled"],
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )

    if "command" not in server_cfg:
        return ServerProbeResult(
            server=server_name,
            status="skipped",
            diagnostics=["Non-stdio transport"],
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )

    client: Optional[StdioJsonRpcClient] = None
    try:
        argv, cwd, env = _resolve_command_and_args(server_cfg, config_dir=config_dir)
        client = StdioJsonRpcClient(argv=argv, cwd=cwd, env=env)
        client.start()
        client.initialize(timeout=timeout)
        tools = client.list_tools(timeout=timeout)
        raw_tokens = sum(estimate_tokens(t) for t in tools)
        minified_tokens = sum(estimate_tokens(minify_tool_schema(t)) for t in tools)
        diagnostics = diagnose_schema_bloat(tools)
        return ServerProbeResult(
            server=server_name,
            status="ok",
            tool_count=len(tools),
            raw_tokens=raw_tokens,
            minified_tokens=minified_tokens,
            diagnostics=diagnostics,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            tools=tools,
        )
    except TimeoutError as exc:
        return ServerProbeResult(
            server=server_name,
            status="timeout",
            diagnostics=["Timeout"],
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            error=str(exc),
        )
    except Exception as exc:
        return ServerProbeResult(
            server=server_name,
            status="error",
            diagnostics=["Probe failed"],
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            error=str(exc),
        )
    finally:
        if client is not None:
            client.close()


def audit_config(
    config_path: Path,
    timeout: float = 8.0,
    max_workers: int = 4,
) -> AuditReport:
    """Probe all servers in an MCP config file and compute Before vs After schema tax."""
    t0 = time.perf_counter()
    servers_map = load_mcp_config(config_path)
    config_dir = config_path.resolve().parent

    ordered_names = list(servers_map.keys())
    results_by_name: Dict[str, ServerProbeResult] = {}

    if ordered_names:
        workers = max(1, min(max_workers, len(ordered_names)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            future_map = {
                pool.submit(probe_server, name, servers_map[name], config_dir, timeout): name
                for name in ordered_names
            }
            for fut in concurrent.futures.as_completed(future_map):
                name = future_map[fut]
                results_by_name[name] = fut.result()

    ordered_results = [results_by_name[name] for name in ordered_names]
    healthy = [r for r in ordered_results if r.status == "ok"]
    total_tools = sum(r.tool_count for r in healthy)
    before_tokens = sum(r.raw_tokens for r in healthy)
    minified_catalog_tokens = sum(r.minified_tokens for r in healthy)
    after_tokens = estimate_tokens(PROXY_MICROKERNEL_TOOLS)

    if before_tokens > 0:
        saved_tokens = max(0, before_tokens - after_tokens)
        reduction_pct = (saved_tokens / before_tokens) * 100.0
    else:
        saved_tokens = 0
        reduction_pct = 0.0

    return AuditReport(
        config_path=str(config_path.resolve()),
        servers=ordered_results,
        total_servers=len(ordered_results),
        healthy_servers=len(healthy),
        total_tools=total_tools,
        before_tokens=before_tokens,
        after_tokens=after_tokens,
        saved_tokens=saved_tokens,
        reduction_pct=reduction_pct,
        minified_catalog_tokens=minified_catalog_tokens,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
    )
