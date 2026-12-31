#!/usr/bin/env python3
"""
agent-email MCP server — the same mailbox, as MCP tools.

A thin, stdlib-only wrapper around email_client.py. It spawns the CLI as a
subprocess (cwd = this script's folder, so .env resolution is identical) and
returns its stdout as tool content. No new dependencies: the MCP stdio
transport is newline-delimited JSON-RPC, implemented here by hand.

Zero behaviour change: if email_client.py would fail from the shell, the MCP
tool returns the same error. Secrets stay env-only and are never logged.

Run (stdio transport, local only):
    python3 mcp_server.py

Client config examples (Claude Desktop / Cursor / mcporter) are in README.md.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLIENT = HERE / "email_client.py"
PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "agent-email", "version": "1.3.0"}
TOOL_TIMEOUT_S = 120

TOOLS = [
    {
        "name": "email_send",
        "description": "Send an email from the agent's mailbox. Markdown body auto-converts to clean HTML.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address"},
                "subject": {"type": "string"},
                "body": {"type": "string", "description": "Message body (Markdown OK). Either body or body_file is required."},
                "body_file": {"type": "string", "description": "Path to a file whose contents become the body"},
                "attach": {"type": "string", "description": "Attachment path(s), comma-separated"},
            },
            "required": ["to", "subject"],
        },
    },
    {
        "name": "email_inbox",
        "description": "List unread emails in the agent's inbox.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 10}},
        },
    },
    {
        "name": "email_read",
        "description": "Read a specific email by its IMAP id (from email_inbox / email_search).",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "email_search",
        "description": "Search the inbox. Query prefixes: FROM x, SUBJECT y, BODY z, or bare text (searches subject).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "email_reply",
        "description": "Reply to an email by id (proper In-Reply-To threading).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["id", "body"],
        },
    },
    {
        "name": "email_calendar",
        "description": "Show upcoming calendar events (read-only, from the configured iCal feed).",
        "inputSchema": {
            "type": "object",
            "properties": {"days": {"type": "integer", "default": 7}},
        },
    },
    {
        "name": "email_invite",
        "description": "Send a calendar invite (.ics) via email. 'when' is 'YYYY-MM-DD HH:MM' in Bangkok time unless an offset is given.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string", "description": "Meeting title"},
                "when": {"type": "string"},
                "duration": {"type": "integer", "default": 60, "description": "Minutes"},
                "location": {"type": "string"},
                "description": {"type": "string"},
            },
            "required": ["to", "subject", "when"],
        },
    },
]


def _argv_for(tool: str, args: dict) -> list:
    a = [sys.executable, str(CLIENT)]
    if tool == "email_send":
        a += ["send", "--to", args["to"], "--subject", args["subject"]]
        if args.get("body"):
            a += ["--body", args["body"]]
        if args.get("body_file"):
            a += ["--body-file", args["body_file"]]
        if args.get("attach"):
            a += ["--attach", args["attach"]]
    elif tool == "email_inbox":
        a += ["inbox", "--limit", str(args.get("limit", 10))]
    elif tool == "email_read":
        a += ["read", str(args["id"])]
    elif tool == "email_search":
        a += ["search", args["query"], "--limit", str(args.get("limit", 10))]
    elif tool == "email_reply":
        a += ["reply", str(args["id"]), "--body", args["body"]]
    elif tool == "email_calendar":
        a += ["calendar", "--days", str(args.get("days", 7))]
    elif tool == "email_invite":
        a += ["invite", "--to", args["to"], "--subject", args["subject"], "--when", args["when"]]
        if args.get("duration"):
            a += ["--duration", str(args["duration"])]
        if args.get("location"):
            a += ["--location", args["location"]]
        if args.get("description"):
            a += ["--description", args["description"]]
    else:
        raise ValueError(f"unknown tool: {tool}")
    return a


def _call_tool(name: str, args: dict) -> dict:
    argv = _argv_for(name, args or {})
    try:
        proc = subprocess.run(argv, cwd=str(HERE), capture_output=True, text=True,
                              timeout=TOOL_TIMEOUT_S, env=os.environ.copy())
    except subprocess.TimeoutExpired:
        return {"content": [{"type": "text", "text": f"ERROR: {name} timed out after {TOOL_TIMEOUT_S}s"}], "isError": True}
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0:
        text = (out + "\n" + err).strip() or f"{name} failed with exit code {proc.returncode}"
        return {"content": [{"type": "text", "text": text}], "isError": True}
    # The CLI prints WARN lines about .env permissions to stderr on success — keep output clean.
    warn = "\n".join(ln for ln in err.splitlines() if ln.startswith("WARN:"))
    text = out if not warn else (out + "\n" + warn)
    return {"content": [{"type": "text", "text": text}], "isError": False}


def _reply(mid, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": mid}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        method = req.get("method", "")
        mid = req.get("id")
        if method == "initialize":
            _reply(mid, {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            })
        elif method == "ping":
            _reply(mid, {})
        elif method == "tools/list":
            _reply(mid, {"tools": TOOLS})
        elif method == "tools/call":
            params = req.get("params") or {}
            name = params.get("name", "")
            if name not in {t["name"] for t in TOOLS}:
                _reply(mid, error={"code": -32602, "message": f"unknown tool: {name}"})
                continue
            try:
                _reply(mid, _call_tool(name, params.get("arguments") or {}))
            except Exception as e:  # never crash the transport on a tool failure
                _reply(mid, {"content": [{"type": "text", "text": f"ERROR: {type(e).__name__}: {e}"}], "isError": True})
        elif method.startswith("notifications/"):
            continue  # notifications need no response
        elif mid is not None:
            _reply(mid, error={"code": -32601, "message": f"method not found: {method}"})


if __name__ == "__main__":
    main()
