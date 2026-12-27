#!/usr/bin/env python3
"""
C# code navigation for AI agents, using csharp-ls.

A background daemon keeps one csharp-ls process per workspace and shuts it
down after a configurable idle time.

Usage:
    lsp-query definition <file> <line> <col>
    lsp-query references <file> <line> <col>
    lsp-query hover <file> <line> <col>
    lsp-query symbols <file>
    lsp-query diagnostics <file>
    lsp-query completions <file> <line> <col>
    lsp-query signature <file> <line> <col>
    lsp-query rename <file> <line> <col> <new_name>
    lsp-query workspace-symbols <query>
    lsp-query servers                              List running servers
    lsp-query shutdown [csharp]                     Stop the daemon, or only the servers

Lines and columns are 1-indexed (human-friendly).

Environment:
    LSP_WORKSPACE   Override workspace root (default: git root or cwd).
                    Read on every call, so one daemon can serve several workspaces.
    LSP_SERVER      Command to run instead of csharp-ls. It is executed as given
                    (read by the daemon)
    LSP_TIMEOUT     Server idle timeout in seconds (default: 300, read by the daemon)
    LSP_DEBUG_LOG   Append a debug log to this file (default: no log, read by the daemon)
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import signal
import shutil
from pathlib import Path
from urllib.parse import quote, unquote_to_bytes


EXTENSIONS = (".cs", ".csx")
DEBUG_LOG = os.environ.get("LSP_DEBUG_LOG")


def check_file(filepath):
    """Return an error message if the file is not C#, else None."""
    ext = Path(filepath).suffix
    if ext.lower() in EXTENSIONS:
        return None
    return f"Unsupported file type: {ext or filepath}. Only C# files ({', '.join(EXTENSIONS)}) are supported"


def check_shutdown_target(target):
    if target in (None, "csharp"):
        return None
    return f"Unknown language: {target}. Use 'shutdown csharp' or 'shutdown'"


def get_server_cmd():
    """Get the server command, or None if csharp-ls is not installed."""
    override = os.environ.get("LSP_SERVER")
    if override:
        return override.split()
    return ["csharp-ls"] if shutil.which("csharp-ls") else None


def debug_log(text):
    if not DEBUG_LOG:
        return
    try:
        fd = os.open(DEBUG_LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "ab") as f:
            f.write((text + "\n").encode("utf-8", errors="replace"))
    except OSError:
        pass  # a broken log must not break the query


# ---------------------------------------------------------------------------
# JSON-RPC / LSP protocol helpers
# ---------------------------------------------------------------------------

def encode_msg(obj):
    body = json.dumps(obj).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    return header + body


def read_msg(stream):
    """Read one LSP JSON-RPC message from a byte stream."""
    headers = {}
    while True:
        line = b""
        while not line.endswith(b"\r\n"):
            ch = stream.read(1)
            if not ch:
                return None
            line += ch
        line = line.strip()
        if not line:
            break
        k, v = line.decode("ascii").split(":", 1)
        headers[k.strip().lower()] = v.strip()
    length = int(headers.get("content-length", 0))
    if length == 0:
        return None
    body = b""
    while len(body) < length:
        chunk = stream.read(length - len(body))
        if not chunk:
            return None
        body += chunk
    return json.loads(body.decode("utf-8"))


def uri(path):
    return "file://" + quote(os.fsencode(os.path.abspath(path)))


def path_from_uri(u):
    if u.startswith("file://"):
        return os.fsdecode(unquote_to_bytes(u[7:]))
    return u


# ---------------------------------------------------------------------------
# LSP Client (manages a single language server subprocess)
# ---------------------------------------------------------------------------

LOAD_SIGNAL_TIMEOUT = 30  # for the server to announce that it started loading
LOAD_TIMEOUT = 90  # per query, for the announced load to finish
REQUEST_TIMEOUT = 30
DIAGNOSTICS_TIMEOUT = 30  # for the first diagnostics of a newly opened file


class ServerNotReadyError(Exception):
    """The language server has not loaded the solution, so it cannot answer."""


class ServerDiedError(Exception):
    """The language server exited or closed its output stream."""


class NoAnswerError(Exception):
    """The query has no answer, which is not the same as an empty result."""


class LSPClient:
    def __init__(self, workspace, server_cmd):
        self.workspace = os.path.abspath(workspace)
        self.server_cmd = server_cmd
        self._id = 0
        self._pending = {}
        self._lock = threading.Lock()
        self._proc = None
        self._reader_thread = None
        self._initialized = False
        self._open_files = {}  # uri -> (mtime_ns, size) of the text we sent
        # Keyed by decoded path, not URI: servers differ in how they percent-encode.
        self._diagnostics = {}
        self._reader_done = False
        self._awaiting_load = False
        self._load_tokens = set()  # $/progress tokens that have not ended
        self._load_begun = False
        self._load_status = ""
        self._load_error = None

    @property
    def alive(self):
        return (self._proc is not None and self._proc.poll() is None
                and not self._reader_done)

    def _died(self):
        try:
            # The pipes close slightly before the exit code is available.
            code = self._proc.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            code = None
        detail = "connection closed" if code is None else f"exit code {code}"
        return ServerDiedError(f"csharp server died ({detail})")

    def start(self):
        self._proc = subprocess.Popen(
            self.server_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader_thread.start()
        self._initialize()

    def _reader_loop(self):
        try:
            self._read_messages()
        finally:
            with self._lock:
                self._reader_done = True
                pending = list(self._pending.values())
                self._pending.clear()
            for ev in pending:
                ev["event"].set()

    def _read_messages(self):
        # Read until EOF, not until the process exits, so that a response
        # written just before the exit is still delivered.
        while True:
            try:
                msg = read_msg(self._proc.stdout)
            except Exception:
                break
            if msg is None:
                break
            # Server-to-client request (has both "method" and "id")
            # e.g. client/registerCapability, window/workDoneProgress/create
            if "method" in msg and "id" in msg:
                self._handle_server_request(msg)
                continue
            if "method" in msg and "id" not in msg:
                self._handle_notification(msg)
                continue
            msg_id = msg.get("id")
            if msg_id is not None:
                with self._lock:
                    ev = self._pending.pop(msg_id, None)
                if ev:
                    ev["result"] = msg
                    ev["event"].set()

    def _handle_server_request(self, msg):
        """Respond to server-to-client requests (e.g. client/registerCapability)."""
        rid = msg["id"]
        method = msg.get("method", "")
        debug_log(f"[srv-req] {method} id={rid}")
        response = {"jsonrpc": "2.0", "id": rid, "result": None}
        try:
            data = encode_msg(response)
            with self._lock:
                self._proc.stdin.write(data)
                self._proc.stdin.flush()
        except Exception as e:
            debug_log(f"[srv-req-err] {method}: {e}")

    def _handle_notification(self, msg):
        method = msg.get("method", "")
        debug_log(f"[notif] {method}")
        if method == "textDocument/publishDiagnostics":
            params = msg.get("params", {})
            debug_log(f"  uri={params.get('uri', '')}")
            self._diagnostics[path_from_uri(params.get("uri", ""))] = params.get("diagnostics", [])
        elif method == "$/progress":
            params = msg.get("params", {})
            value = params.get("value", {})
            if value.get("kind") == "begin":
                self._load_tokens.add(params.get("token"))
                self._load_begun = True
            elif value.get("kind") == "end":
                self._load_tokens.discard(params.get("token"))
            self._load_status = value.get("message") or value.get("title") or self._load_status
        elif method == "window/logMessage" and self._awaiting_load:
            # Without a project csharp-ls logs this and never answers a query.
            text = msg.get("params", {}).get("message", "")
            if "sln files found on" in text:
                self._load_error = f"No .sln, .slnx or .csproj found in {self.workspace}"

    def _send_request(self, method, params, timeout=None):
        """Return the response. Raises if there is none or if it is an error."""
        if timeout is None:
            timeout = REQUEST_TIMEOUT
        with self._lock:
            self._id += 1
            rid = self._id
        msg = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}
        ev = {"event": threading.Event(), "result": None}
        with self._lock:
            if self._reader_done:
                raise self._died()
            self._pending[rid] = ev
            self._write(msg)
        deadline = time.monotonic() + timeout
        while not ev["event"].wait(timeout=min(0.5, max(0, deadline - time.monotonic()))):
            # A child of the server can keep stdout open after the server is
            # gone, so EOF alone is not enough to notice the exit.
            if self._proc.poll() is not None:
                ev["event"].wait(timeout=0.5)
                break
            if time.monotonic() >= deadline:
                with self._lock:
                    self._pending.pop(rid, None)
                raise NoAnswerError(
                    f"csharp server did not answer {method} within {timeout} seconds. "
                    "This does not mean there are no results; run the query again")
        if ev["result"] is None:
            raise self._died()
        error = ev["result"].get("error")
        if error:
            raise NoAnswerError(f"csharp server failed on {method}: {error.get('message', error)}")
        return ev["result"]

    def _send_notification(self, method, params):
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        with self._lock:
            self._write(msg)

    def _write(self, msg):
        """Send one message. The caller holds self._lock."""
        try:
            self._proc.stdin.write(encode_msg(msg))
            self._proc.stdin.flush()
        except OSError as e:
            raise self._died() from e

    def wait_until_loaded(self):
        """Wait for csharp-ls to load the solution. An LSP_SERVER that does not
        identify itself as csharp-ls is not waited for.

        While loading, csharp-ls up to 0.21 ignores didOpen and answers queries
        with empty results. Newer versions hold the answers back until they
        are done, which can take longer than our request timeout.
        """
        start = time.monotonic()
        while self._awaiting_load:
            alive = self.alive
            if not alive:
                # csharp-ls 0.28 aborts right after logging that there is no
                # project; let the reader get to that message.
                self._reader_thread.join(timeout=1)
            if self._load_error:
                self.kill()  # so that the next query looks for a project again
                raise ServerNotReadyError(self._load_error)
            if not alive:
                raise self._died()
            waited = time.monotonic() - start
            if self._load_begun:
                if not self._load_tokens:
                    self._awaiting_load = False
                elif waited > LOAD_TIMEOUT:
                    raise ServerNotReadyError(
                        f"csharp server is still loading the solution "
                        f"({self._load_status}). Run the query again to keep waiting")
            elif waited > LOAD_SIGNAL_TIMEOUT:
                self._awaiting_load = False
            if self._awaiting_load:
                time.sleep(0.1)

    def _initialize(self):
        result = self._send_request("initialize", {
            "processId": os.getpid(),
            "rootUri": uri(self.workspace),
            "rootPath": self.workspace,
            "capabilities": {
                "textDocument": {
                    "definition": {"dynamicRegistration": False},
                    "references": {"dynamicRegistration": False},
                    "hover": {"contentFormat": ["plaintext", "markdown"]},
                    "completion": {"completionItem": {"snippetSupport": False}},
                    "signatureHelp": {"signatureInformation": {"parameterInformation": {"labelOffsetSupport": True}}},
                    "documentSymbol": {"hierarchicalDocumentSymbolSupport": True},
                    "rename": {"prepareSupport": True},
                    "publishDiagnostics": {"relatedInformation": True},
                },
                "workspace": {
                    "symbol": {"dynamicRegistration": False},
                },
                "window": {"workDoneProgress": True},
            },
        }, timeout=60)
        info = ((result or {}).get("result") or {}).get("serverInfo") or {}
        self._awaiting_load = info.get("name") == "csharp-ls"
        self._send_notification("initialized", {})
        if self._awaiting_load:
            # Newer versions start loading only when the first request arrives.
            with self._lock:
                self._id += 1
                self._write({"jsonrpc": "2.0", "id": self._id, "method": "textDocument/hover",
                             "params": {"textDocument": {"uri": uri(os.path.join(self.workspace, "_.cs"))},
                                        "position": {"line": 0, "character": 0}}})
        self._initialized = True
        return result

    def _open_file(self, filepath):
        furi = uri(filepath)
        diag_key = path_from_uri(furi)
        try:
            st = os.stat(filepath)
            stamp = (st.st_mtime_ns, st.st_size)
        except FileNotFoundError:
            stamp = None
        if furi in self._open_files:
            if self._open_files[furi] == stamp:
                return furi
            # The file changed (or was deleted) on disk since we sent it. Close
            # and reopen it so the server answers from the current contents
            # instead of the snapshot it got on the first query.
            self._send_notification("textDocument/didClose", {
                "textDocument": {"uri": furi},
            })
            del self._open_files[furi]
            self._diagnostics.pop(diag_key, None)
        if stamp is None:
            raise NoAnswerError(f"File not found: {filepath}")
        text = Path(filepath).read_text(encoding="utf-8", errors="replace")
        self._send_notification("textDocument/didOpen", {
            "textDocument": {
                "uri": furi,
                "languageId": "csharp",
                "version": 1,
                "text": text,
            }
        })
        self._open_files[furi] = stamp
        # Wait for server to process the file. Roslyn-based servers (e.g. csharp-ls)
        # need time to load the project and compile. Wait until diagnostics arrive
        # for this file, or up to a timeout.
        deadline = time.time() + DIAGNOSTICS_TIMEOUT
        while time.time() < deadline:
            if diag_key in self._diagnostics:
                break
            if not self.alive:
                raise self._died()
            time.sleep(0.5)
        else:
            # Even if no diagnostics, give a minimum settling time
            time.sleep(1)
        return furi

    def definition(self, filepath, line, col):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/definition", {
            "textDocument": {"uri": furi},
            "position": {"line": line, "character": col},
        })
        return self._format_locations(resp)

    def references(self, filepath, line, col):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/references", {
            "textDocument": {"uri": furi},
            "position": {"line": line, "character": col},
            "context": {"includeDeclaration": True},
        })
        return self._format_locations(resp)

    def hover(self, filepath, line, col):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/hover", {
            "textDocument": {"uri": furi},
            "position": {"line": line, "character": col},
        })
        if not resp or "result" not in resp:
            return "No hover info"
        result = resp["result"]
        if result is None:
            return "No hover info"
        contents = result.get("contents", "")
        if isinstance(contents, dict):
            return contents.get("value", str(contents))
        if isinstance(contents, list):
            parts = []
            for c in contents:
                parts.append(c.get("value", str(c)) if isinstance(c, dict) else str(c))
            return "\n".join(parts)
        return str(contents)

    def symbols(self, filepath):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/documentSymbol", {
            "textDocument": {"uri": furi},
        })
        if not resp or "result" not in resp:
            return "No symbols"
        return self._format_symbols(resp["result"], filepath)

    def workspace_symbols(self, query):
        resp = self._send_request("workspace/symbol", {"query": query})
        if not resp or "result" not in resp:
            return "No symbols found"
        result = resp["result"]
        if not result:
            return "No symbols found"
        lines = []
        for sym in result:
            loc = sym.get("location", {})
            fpath = path_from_uri(loc.get("uri", ""))
            rng = loc.get("range", {}).get("start", {})
            ln = rng.get("line", 0) + 1
            kind = _SYMBOL_KINDS.get(sym.get("kind", 0), "unknown")
            container = sym.get("containerName", "")
            prefix = f"{container}." if container else ""
            lines.append(f"  {kind:12s} {prefix}{sym['name']:30s} {fpath}:{ln}")
        return "\n".join(lines)

    def diagnostics(self, filepath):
        furi = self._open_file(filepath)
        time.sleep(1.0)
        if not self.alive:
            raise self._died()
        diags = self._diagnostics.get(path_from_uri(furi))
        if diags is None:
            raise NoAnswerError(
                "csharp server has not sent diagnostics for this file. "
                "This does not mean there are none; run the query again")
        if not diags:
            return "No diagnostics"
        lines = []
        for d in diags:
            rng = d.get("range", {}).get("start", {})
            ln = rng.get("line", 0) + 1
            col = rng.get("character", 0) + 1
            sev = {1: "error", 2: "warning", 3: "info", 4: "hint"}.get(d.get("severity", 3), "info")
            msg = d.get("message", "")
            rule = d.get("code", "")
            lines.append(f"  {sev:8s} L{ln}:{col:3d}  {msg}" + (f"  [{rule}]" if rule else ""))
        return "\n".join(lines)

    def completions(self, filepath, line, col):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/completion", {
            "textDocument": {"uri": furi},
            "position": {"line": line, "character": col},
        })
        if not resp or "result" not in resp:
            return "No completions"
        result = resp["result"]
        items = result.get("items", []) if isinstance(result, dict) else result
        if not items:
            return "No completions"
        lines = []
        for item in items[:20]:
            kind = _COMPLETION_KINDS.get(item.get("kind", 0), "")
            detail = item.get("detail", "")
            label = item.get("label", "")
            lines.append(f"  {kind:12s} {label:30s} {detail}")
        if len(items) > 20:
            lines.append(f"  ... and {len(items) - 20} more")
        return "\n".join(lines)

    def signature(self, filepath, line, col):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/signatureHelp", {
            "textDocument": {"uri": furi},
            "position": {"line": line, "character": col},
        })
        if not resp or "result" not in resp or resp["result"] is None:
            return "No signature info"
        result = resp["result"]
        sigs = result.get("signatures", [])
        if not sigs:
            return "No signature info"
        lines = []
        active = result.get("activeSignature", 0)
        for i, sig in enumerate(sigs):
            marker = ">> " if i == active else "   "
            label = sig.get("label", "")
            doc = sig.get("documentation", "")
            if isinstance(doc, dict):
                doc = doc.get("value", "")
            lines.append(f"{marker}{label}")
            if doc:
                lines.append(f"      {doc[:200]}")
        return "\n".join(lines)

    def rename(self, filepath, line, col, new_name):
        furi = self._open_file(filepath)
        resp = self._send_request("textDocument/rename", {
            "textDocument": {"uri": furi},
            "position": {"line": line, "character": col},
            "newName": new_name,
        })
        if not resp or "result" not in resp or resp["result"] is None:
            return "Rename not available"
        result = resp["result"]
        changes = result.get("changes", {})
        if not changes:
            doc_changes = result.get("documentChanges", [])
            if not doc_changes:
                return "No changes"
            lines = []
            for dc in doc_changes:
                fpath = path_from_uri(dc.get("textDocument", {}).get("uri", ""))
                edits = dc.get("edits", [])
                lines.append(f"  {fpath}: {len(edits)} edit(s)")
                for e in edits[:10]:
                    rng = e.get("range", {})
                    start = rng.get("start", {})
                    lines.append(f"    L{start.get('line',0)+1}:{start.get('character',0)+1} -> {e.get('newText','')!r}")
            return "\n".join(lines)
        lines = []
        for furi_key, edits in changes.items():
            fpath = path_from_uri(furi_key)
            lines.append(f"  {fpath}: {len(edits)} edit(s)")
            for e in edits[:10]:
                rng = e.get("range", {})
                start = rng.get("start", {})
                lines.append(f"    L{start.get('line',0)+1}:{start.get('character',0)+1} -> {e.get('newText','')!r}")
        return "\n".join(lines)

    def shutdown(self):
        if self._proc and self._proc.poll() is None:
            try:
                self._send_request("shutdown", {}, timeout=5)
                self._send_notification("exit", {})
                self._proc.wait(timeout=5)
            except Exception:
                self.kill()
        self._initialized = False

    def kill(self):
        if self._proc and self._proc.poll() is None:
            self._proc.kill()
            self._proc.wait()

    def _format_locations(self, resp):
        if not resp or "result" not in resp:
            return "Not found"
        result = resp["result"]
        if result is None:
            return "Not found"
        if isinstance(result, dict):
            result = [result]
        if not result:
            return "Not found"
        lines = []
        for loc in result:
            if "targetUri" in loc:
                fpath = path_from_uri(loc["targetUri"])
                rng = loc.get("targetSelectionRange", loc.get("targetRange", {})).get("start", {})
            else:
                fpath = path_from_uri(loc.get("uri", ""))
                rng = loc.get("range", {}).get("start", {})
            ln = rng.get("line", 0) + 1
            col = rng.get("character", 0) + 1
            try:
                fpath = os.path.relpath(fpath, self.workspace)
            except ValueError:
                pass
            lines.append(f"  {fpath}:{ln}:{col}")
        return "\n".join(lines)

    def _format_symbols(self, symbols, filepath, indent=0):
        if not symbols:
            return "No symbols"
        lines = []
        prefix = "  " * indent
        for sym in symbols:
            name = sym.get("name", "")
            kind = _SYMBOL_KINDS.get(sym.get("kind", 0), "unknown")
            rng = sym.get("selectionRange", sym.get("range", {}))
            start = rng.get("start", {})
            ln = start.get("line", 0) + 1
            detail = sym.get("detail", "")
            detail_str = f"  ({detail})" if detail else ""
            lines.append(f"{prefix}  {kind:12s} {name:30s} L{ln}{detail_str}")
            children = sym.get("children", [])
            if children:
                lines.append(self._format_symbols(children, filepath, indent + 1))
        return "\n".join(lines)


_SYMBOL_KINDS = {
    1: "file", 2: "module", 3: "namespace", 4: "package", 5: "class",
    6: "method", 7: "property", 8: "field", 9: "constructor", 10: "enum",
    11: "interface", 12: "function", 13: "variable", 14: "constant",
    15: "string", 16: "number", 17: "boolean", 18: "array", 19: "object",
    20: "key", 21: "null", 22: "enummember", 23: "struct", 24: "event",
    25: "operator", 26: "typeparam",
}

_COMPLETION_KINDS = {
    1: "text", 2: "method", 3: "function", 4: "constructor", 5: "field",
    6: "variable", 7: "class", 8: "interface", 9: "module", 10: "property",
    11: "unit", 12: "value", 13: "enum", 14: "keyword", 15: "snippet",
    16: "color", 17: "file", 18: "reference", 19: "folder", 20: "enummember",
    21: "constant", 22: "struct", 23: "event", 24: "operator", 25: "typeparam",
}


# ---------------------------------------------------------------------------
# Daemon (one LSPClient per workspace, single process)
# ---------------------------------------------------------------------------

SOCK_DIR = os.path.expanduser("~/.cache/lsp-query")
DEFAULT_TIMEOUT = 300


def _sock_path():
    return os.environ.get("LSP_SOCK", os.path.join(SOCK_DIR, "daemon.sock"))


def _workspace_root():
    ws = os.environ.get("LSP_WORKSPACE")
    if ws:
        return ws
    try:
        root = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            stderr=subprocess.DEVNULL, text=True
        ).strip()
        if root:
            return root
    except Exception:
        pass
    return os.getcwd()


def _idle_timeout():
    return int(os.environ.get("LSP_TIMEOUT", DEFAULT_TIMEOUT))


class Daemon:
    """Manages LSP clients, one per workspace. Lazy-starts servers on demand.

    The workspace comes with every request, so changing LSP_WORKSPACE (or the
    git root) takes effect immediately instead of being fixed when the daemon
    was forked.
    """

    def __init__(self):
        self._clients = {}  # workspace -> LSPClient
        self._last_used = {}  # workspace -> timestamp
        self._lock = threading.Lock()

    def get_client(self, workspace):
        """Get or start the LSP client for the given workspace."""
        key = os.path.abspath(workspace)
        with self._lock:
            client = self._clients.get(key)
            if client and client.alive:
                self._last_used[key] = time.time()
                return client
            if client:
                del self._clients[key]
                self._last_used.pop(key, None)
                client.kill()

            server_cmd = get_server_cmd()
            if not server_cmd:
                return None, "csharp-ls not found. Install it with scripts/setup.sh"

            client = LSPClient(key, server_cmd)
            try:
                client.start()
            except Exception as e:
                client.kill()
                return None, f"Failed to start csharp server: {e}"
            except BaseException:
                # SIGTERM during startup: the client is not registered yet, so
                # shutdown_all() would miss its process.
                client.kill()
                raise

            self._clients[key] = client
            self._last_used[key] = time.time()
            return client

    def _shutdown_key(self, key):
        with self._lock:
            client = self._clients.pop(key, None)
            self._last_used.pop(key, None)
        if client:
            client.shutdown()

    def shutdown_all(self):
        """Stop every server. Returns whether there was one."""
        with self._lock:
            keys = list(self._clients)
        for key in keys:
            self._shutdown_key(key)
        return bool(keys)

    def cleanup_idle(self, timeout):
        """Shut down servers that have been idle longer than timeout."""
        now = time.time()
        with self._lock:
            idle_keys = [
                key for key, ts in self._last_used.items()
                if now - ts > timeout
            ]
        for key in idle_keys:
            self._shutdown_key(key)

    def active_servers(self):
        """Return list of (workspace, idle_seconds) for active servers."""
        now = time.time()
        with self._lock:
            return [
                (ws, now - self._last_used.get(ws, now))
                for ws, client in self._clients.items()
                if client.alive
            ]

    @property
    def has_clients(self):
        with self._lock:
            return len(self._clients) > 0


def _release_daemon_files(sock_path, sock_id, pid_path):
    """Remove the socket and pid files unless another daemon has replaced them.

    Call this while the listening socket is still open: that keeps its inode
    in use, so a newer socket file cannot have been given the same number.
    """
    try:
        st = os.stat(sock_path)
        if (st.st_dev, st.st_ino) == sock_id:
            os.unlink(sock_path)
    except FileNotFoundError:
        pass
    try:
        if Path(pid_path).read_text().strip() == str(os.getpid()):
            os.unlink(pid_path)
    except FileNotFoundError:
        pass


def _write_pid_file(pid_path):
    """Write our pid to a new file, never through an existing symlink."""
    try:
        os.unlink(pid_path)
    except FileNotFoundError:
        pass
    fd = os.open(pid_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(str(os.getpid()))


def _run_daemon():
    """Run the LSP daemon."""
    sock_path = _sock_path()
    os.makedirs(os.path.dirname(sock_path), exist_ok=True)

    if os.path.exists(sock_path):
        os.unlink(sock_path)

    daemon = Daemon()

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(sock_path)
    st = os.stat(sock_path)
    sock_id = (st.st_dev, st.st_ino)
    server.listen(5)
    server.settimeout(1.0)

    idle_timeout = _idle_timeout()
    last_activity = time.time()

    def _shutdown_handler(signum, frame):
        # Clean up in the finally block below. Doing it here could deadlock on
        # a lock held by the code this signal interrupted.
        sys.exit(0)

    pid_path = sock_path + ".pid"

    try:
        signal.signal(signal.SIGTERM, _shutdown_handler)
        signal.signal(signal.SIGINT, _shutdown_handler)
        _write_pid_file(pid_path)

        stopping = False
        while not stopping:
            try:
                conn, _ = server.accept()
            except socket.timeout:
                # Periodic idle cleanup.
                daemon.cleanup_idle(idle_timeout)
                if time.time() - last_activity > idle_timeout and not daemon.has_clients:
                    break
                continue

            last_activity = time.time()
            try:
                data = b""
                while True:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                    if b"\n\n" in data:
                        break

                request = json.loads(data.decode("utf-8").strip())
                result = _handle_request(daemon, request)
                if request.get("command") == "shutdown" and request.get("language") is None:
                    stopping = True
                    # Before the reply, so a query sent right after it starts
                    # a new daemon instead of reaching this one.
                    _release_daemon_files(sock_path, sock_id, pid_path)
                response = json.dumps(result).encode("utf-8")
                conn.sendall(response)
            except Exception as e:
                try:
                    conn.sendall(json.dumps({"error": str(e)}).encode("utf-8"))
                except Exception:
                    pass
            finally:
                conn.close()
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        _release_daemon_files(sock_path, sock_id, pid_path)
        server.close()
        daemon.shutdown_all()


def _handle_request(daemon, req):
    cmd = req.get("command", "")

    if cmd == "ping":
        return {"result": "pong"}
    if cmd == "shutdown":
        target = req.get("language")
        error = check_shutdown_target(target)
        if error:
            return {"error": error}
        stopped = daemon.shutdown_all()
        if target is None:
            return {"result": "shutdown all"}
        return {"result": "shutdown csharp" if stopped else "csharp not running"}
    if cmd == "servers":
        active = daemon.active_servers()
        if not active:
            return {"result": "No active servers"}
        lines = []
        for ws, idle in active:
            lines.append(f"  {'csharp':15s}  idle {idle:4.0f}s  {ws}")
        return {"result": "\n".join(lines)}
    filepath = req.get("file")
    if filepath:
        error = check_file(filepath)
        if error:
            return {"error": error}

    workspace = req.get("workspace") or _workspace_root()
    result = daemon.get_client(workspace)
    if isinstance(result, tuple):
        # Error case: (None, error_message)
        return {"error": result[1]}
    client = result
    client.wait_until_loaded()

    line = req.get("line", 1) - 1
    col = req.get("col", 1) - 1

    if cmd == "definition":
        return {"result": client.definition(filepath, line, col)}
    elif cmd == "references":
        return {"result": client.references(filepath, line, col)}
    elif cmd == "hover":
        return {"result": client.hover(filepath, line, col)}
    elif cmd == "symbols":
        return {"result": client.symbols(filepath)}
    elif cmd == "diagnostics":
        return {"result": client.diagnostics(filepath)}
    elif cmd == "completions":
        return {"result": client.completions(filepath, line, col)}
    elif cmd == "signature":
        return {"result": client.signature(filepath, line, col)}
    elif cmd == "rename":
        new_name = req.get("new_name", "")
        return {"result": client.rename(filepath, line, col, new_name)}
    elif cmd == "workspace-symbols":
        query = req.get("query", "")
        return {"result": client.workspace_symbols(query)}
    else:
        return {"error": f"Unknown command: {cmd}"}


# ---------------------------------------------------------------------------
# Client: connect to daemon (start it if needed)
# ---------------------------------------------------------------------------

def _ensure_daemon():
    sock_path = _sock_path()
    pid_path = sock_path + ".pid"

    if os.path.exists(pid_path):
        try:
            pid = int(Path(pid_path).read_text().strip())
            os.kill(pid, 0)
            result = _send_to_daemon({"command": "ping"})
            if result and result.get("result") == "pong":
                return True
        except (OSError, ValueError, ConnectionRefusedError):
            pass

    for f in [sock_path, pid_path]:
        if os.path.exists(f):
            os.unlink(f)

    pid = os.fork()
    if pid == 0:
        os.setsid()
        devnull = os.open(os.devnull, os.O_RDWR)
        os.dup2(devnull, 0)
        os.dup2(devnull, 1)
        os.dup2(devnull, 2)
        os.close(devnull)
        _run_daemon()
        sys.exit(0)
    else:
        for _ in range(50):
            time.sleep(0.1)
            if os.path.exists(sock_path):
                try:
                    result = _send_to_daemon({"command": "ping"})
                    if result and result.get("result") == "pong":
                        return True
                except Exception:
                    continue
        print("Warning: daemon did not start in time", file=sys.stderr)
        return False


def _daemon_pid():
    try:
        return int(Path(_sock_path() + ".pid").read_text().strip())
    except (OSError, ValueError):
        return None


def _wait_for_exit(pid, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except OSError:
            return True
        time.sleep(0.05)
    return False


def _end_old_daemon(pid):
    """Up to 1.2.1 the daemon survives a shutdown request, so signal it."""
    if _wait_for_exit(pid, 2):
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return
    _wait_for_exit(pid, 5)


def _send_to_daemon(request):
    sock_path = _sock_path()
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    # Longer than the slowest query: initialize 60 s, LOAD_TIMEOUT 90 s,
    # opening the file 31 s, the request itself 30 s.
    conn.settimeout(240)
    conn.connect(sock_path)
    try:
        data = json.dumps(request).encode("utf-8") + b"\n\n"
        conn.sendall(data)
        response = b""
        while True:
            chunk = conn.recv(65536)
            if not chunk:
                break
            response += chunk
        return json.loads(response.decode("utf-8"))
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

USAGE = """Usage: lsp-query <command> [args...]

Navigation:
  definition <file> <line> <col>          Go to definition
  references <file> <line> <col>          Find all references
  hover <file> <line> <col>               Type/docstring info
  symbols <file>                          List document symbols
  diagnostics <file>                      Show errors/warnings
  completions <file> <line> <col>         Code completions
  signature <file> <line> <col>           Function signature help
  rename <file> <line> <col> <new_name>   Preview rename
  workspace-symbols <query>               Search symbols across workspace

Management:
  servers                                 List running servers
  shutdown [csharp]                       Stop the daemon, or only the servers

Lines and columns are 1-indexed. Only C# files (.cs, .csx) are supported.

Environment:
  LSP_WORKSPACE   Workspace root (default: git root or cwd), read on every call
  LSP_SERVER      Command to run instead of csharp-ls, executed as given
  LSP_TIMEOUT     Daemon idle timeout in seconds (default: 300)
  LSP_DEBUG_LOG   Append a debug log to this file (default: no log)

LSP_SERVER, LSP_TIMEOUT and LSP_DEBUG_LOG are read when the daemon starts.
"""


FILE_COMMANDS = ("definition", "references", "hover", "completions", "signature",
                 "rename", "symbols", "diagnostics")


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd in ("-h", "--help", "help"):
        print(USAGE)
        return

    if cmd == "daemon":
        _run_daemon()
        return

    if cmd == "servers":
        try:
            result = _send_to_daemon({"command": "servers"})
            print(result.get("result", result.get("error", "")))
        except Exception:
            print("No daemon running")
        return

    if cmd == "shutdown":
        target = sys.argv[2] if len(sys.argv) > 2 else None
        error = check_shutdown_target(target)
        if error:
            print(f"Error: {error}", file=sys.stderr)
            sys.exit(1)
        pid = _daemon_pid()
        try:
            result = _send_to_daemon({"command": "shutdown", "language": target})
        except Exception:
            print("No daemon running")
            return
        if target is None and pid:
            _end_old_daemon(pid)
        print(result.get("result", result.get("error", "")))
        return

    if cmd in FILE_COMMANDS and len(sys.argv) > 2:
        # Checked here too: a daemon left over from 1.2.1 would start a server
        # for another language.
        error = check_file(sys.argv[2])
        if error:
            print(f"Error: {error}", file=sys.stderr)
            sys.exit(1)

    _ensure_daemon()

    request = {"command": cmd, "workspace": _workspace_root()}

    if cmd in ("definition", "references", "hover", "completions", "signature"):
        if len(sys.argv) < 5:
            print(f"Usage: lsp-query {cmd} <file> <line> <col>")
            sys.exit(1)
        request["file"] = os.path.abspath(sys.argv[2])
        request["line"] = int(sys.argv[3])
        request["col"] = int(sys.argv[4])

    elif cmd == "rename":
        if len(sys.argv) < 6:
            print(f"Usage: lsp-query {cmd} <file> <line> <col> <new_name>")
            sys.exit(1)
        request["file"] = os.path.abspath(sys.argv[2])
        request["line"] = int(sys.argv[3])
        request["col"] = int(sys.argv[4])
        request["new_name"] = sys.argv[5]

    elif cmd in ("symbols", "diagnostics"):
        if len(sys.argv) < 3:
            print(f"Usage: lsp-query {cmd} <file>")
            sys.exit(1)
        request["file"] = os.path.abspath(sys.argv[2])

    elif cmd == "workspace-symbols":
        if len(sys.argv) < 3:
            print(f"Usage: lsp-query {cmd} <query>")
            sys.exit(1)
        request["query"] = sys.argv[2]

    else:
        print(f"Unknown command: {cmd}")
        print(USAGE)
        sys.exit(1)

    try:
        result = _send_to_daemon(request)
    except ConnectionRefusedError:
        print("Error: could not connect to LSP daemon", file=sys.stderr)
        sys.exit(1)

    if "error" in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        sys.exit(1)

    print(result.get("result", ""))


if __name__ == "__main__":
    main()
