#!/usr/bin/env python3
"""UAMS MCP stdio server（纯标准库，零依赖）。

暴露 4 个 MCP 工具：uams_discover / uams_status / uams_search / uams_write。
底层调用 <uams-root>/uams/uams_memory.py CLI，引擎一行未改。
MCP 只是给支持 MCP 的 AI 客户端（Claude Code / Cursor / Codex …）包的一层皮。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

LOCK_NAME = ".uams-write.lock"


class LockError(RuntimeError):
    pass


class UamsMcpServer:
    def __init__(self, uams_root: str, identity: str):
        self.root = Path(uams_root).resolve()
        self.identity = identity
        self.adapter = self.root / "uams" / "uams_memory.py"
        self._proc_lock = threading.Lock()
        self._lock_path = self.root / LOCK_NAME
        self._lock_fd = None

    def _acquire(self, timeout: float = 15.0) -> None:
        # 文件锁（O_EXCL 原子创建）比目录锁在 Windows 上更可靠
        deadline = time.time() + timeout
        while True:
            try:
                self._lock_fd = os.open(
                    str(self._lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY
                )
                return
            except FileExistsError:
                if time.time() > deadline:
                    raise LockError("写锁等待超时")
                time.sleep(0.1)

    def _release(self) -> None:
        if self._lock_fd is not None:
            try:
                os.close(self._lock_fd)
            except Exception:
                pass
            self._lock_fd = None
        # 稳健删除锁文件（Windows 偶发延迟，重试几次）
        for _ in range(10):
            try:
                if self._lock_path.exists():
                    os.remove(str(self._lock_path))
                else:
                    break
            except Exception:
                pass
            time.sleep(0.05)

    def _cli(self, *cmd, ai_identity: str | None = None) -> str:
        ident = ai_identity or self.identity
        args = [
            sys.executable,
            str(self.adapter),
            "--ai-identity",
            ident,
            "--uams-root",
            str(self.root),
        ] + list(cmd)
        r = subprocess.run(args, capture_output=True, text=True, timeout=120)
        return (r.stdout or "") + (r.stderr or "")

    # ---- tool handlers ----
    def uams_discover(self, a):
        return self._cli("discover")

    def uams_status(self, a):
        return self._cli("status")

    def uams_search(self, a):
        cmd = ["search", a.get("query", "")]
        if a.get("scope"):
            cmd += ["--scope", a["scope"]]
        if a.get("project_path"):
            cmd += ["--project_path", a["project_path"]]
        return self._cli(*cmd, ai_identity=a.get("ai_identity"))

    def uams_write(self, a):
        cmd = ["write"]
        for k in ("title", "body", "type", "source", "confidence", "subject",
                 "project_path", "supersedes"):
            if a.get(k):
                cmd += [f"--{k}", str(a[k])]
        self._acquire()
        try:
            return self._cli(*cmd, ai_identity=a.get("ai_identity"))
        finally:
            self._release()

    TOOLS = [
        {"name": "uams_discover",
         "description": "定位 uams-root、列出支持身份",
         "inputSchema": {"type": "object",
                         "properties": {"ai_identity": {"type": "string"}}}},
        {"name": "uams_status",
         "description": "查看权威状态与版本",
         "inputSchema": {"type": "object",
                         "properties": {"ai_identity": {"type": "string"}}}},
        {"name": "uams_search",
         "description": "跨身份检索记忆（工具无关）",
         "inputSchema": {"type": "object",
                         "properties": {"query": {"type": "string"},
                                        "scope": {"type": "string"},
                                        "project_path": {"type": "string"},
                                        "ai_identity": {"type": "string"}}}},
        {"name": "uams_write",
         "description": "写入记忆条目",
         "inputSchema": {"type": "object",
                         "properties": {"title": {"type": "string"},
                                        "body": {"type": "string"},
                                        "type": {"type": "string"},
                                        "source": {"type": "string"},
                                        "confidence": {"type": "string"},
                                        "subject": {"type": "string"},
                                        "project_path": {"type": "string"},
                                        "supersedes": {"type": "string"},
                                        "ai_identity": {"type": "string"}}}},
    ]

    def handle(self, msg: dict):
        method = msg.get("method")
        mid = msg.get("id")
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"protocolVersion": "2024-11-05",
                               "capabilities": {},
                               "serverInfo": {"name": "uams-mcp", "version": "0.2.0"}}}
        if method == "notifications/initialized":
            return None
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"tools": self.TOOLS}}
        if method == "tools/call":
            name = msg["params"]["name"]
            arguments = msg["params"].get("arguments", {})
            # 显式白名单分发：只允许 tools/list 里声明的 4 个处理器。
            # 2026-12-22 修（ClawHub 复审）：旧实现 getattr(self, name) 会把任意
            # 调用方给的属性名解析成服务端方法（如覆盖内部状态/调用辅助方法），
            # 现在未知名直接报 JSON-RPC 错误，不触碰对象其它属性。
            handlers = {
                "uams_discover": self.uams_discover,
                "uams_status": self.uams_status,
                "uams_search": self.uams_search,
                "uams_write": self.uams_write,
            }
            fn = handlers.get(name)
            if fn is None:
                return {"jsonrpc": "2.0", "id": mid,
                        "error": {"code": -32602,
                                  "message": "unknown tool: %r" % (name,)}}
            try:
                out = fn(arguments)
                return {"jsonrpc": "2.0", "id": mid,
                        "result": {"content": [{"type": "text", "text": out}],
                                   "isError": False}}
            except Exception as e:  # noqa: BLE001
                return {"jsonrpc": "2.0", "id": mid,
                        "result": {"content": [{"type": "text", "text": f"ERROR: {e}"}],
                                   "isError": True}}
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32601, "message": f"unknown method {method}"}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--uams-root", required=True)
    ap.add_argument("--ai-identity", default="workbuddy")
    args = ap.parse_args()
    srv = UamsMcpServer(args.uams_root, args.ai_identity)
    print(f"[uams-mcp] 启动：root={srv.root} identity={srv.identity}",
          file=sys.stderr, flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        resp = srv.handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
