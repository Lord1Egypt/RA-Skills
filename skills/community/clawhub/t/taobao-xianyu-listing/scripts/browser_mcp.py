# -*- coding: utf-8 -*-
"""browser-mcp 直连封装（stdio / jsonrpc）。

可执行文件位置通过环境变量 BROWSER_MCP_EXE 配置；未设置时使用常见默认路径。
典型用法：
    from browser_mcp import BrowserMCP
    c = BrowserMCP()
    r = c.call('tabs_new', {'browser_id': 1, 'url': 'https://...'})
    tid = r['structuredContent']['result']['tab_id']
    snapshot = c.call('dom_cua_get_visible_dom', {'browser_id': 1, 'tab_id': tid})
    ...
    c.close()
"""
import os
import json
import subprocess
import threading
import queue
import time

DEFAULT_EXE = r"C:/Users/86133/.workbuddy/native-runtimes/browser-use/browser-use/bin/browser-mcp.exe"
EXE = os.environ.get("BROWSER_MCP_EXE", DEFAULT_EXE)


class BrowserMCP:
    def __init__(self, exe=None):
        self.exe = exe or EXE
        self.p = subprocess.Popen(
            [self.exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        self.q = queue.Queue()
        self.id = 0

        def rd(s, t):
            while True:
                line = s.readline()
                if not line:
                    break
                self.q.put((t, line))

        threading.Thread(target=rd, args=(self.p.stdout, "O"), daemon=True).start()
        threading.Thread(target=rd, args=(self.p.stderr, "E"), daemon=True).start()
        self.call("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "workbuddy-listing", "version": "1.0"},
        }, method="initialize")

    def _send(self, obj):
        self.p.stdin.write((json.dumps(obj, ensure_ascii=False) + "\n").encode())
        self.p.stdin.flush()

    def call(self, name, arguments=None, method="tools/call", timeout=30):
        self.id += 1
        mid = self.id
        if method == "tools/call":
            msg = {"jsonrpc": "2.0", "id": mid, "method": method,
                   "params": {"name": name, "arguments": arguments or {}}}
        else:
            msg = {"jsonrpc": "2.0", "id": mid, "method": method, "params": arguments or {}}
        self._send(msg)
        end = time.time() + timeout
        while time.time() < end:
            try:
                tag, line = self.q.get(timeout=0.5)
            except queue.Empty:
                continue
            if tag == "E":
                continue
            try:
                data = json.loads(line)
            except Exception:
                continue
            if data.get("id") == mid:
                if "error" in data:
                    raise RuntimeError("MCP error " + str(data["error"]))
                return data.get("result")
        raise TimeoutError("timeout calling " + name)

    def close(self):
        try:
            self.p.terminate()
            self.p.wait(timeout=2)
        except Exception:
            try:
                self.p.kill()
            except Exception:
                pass


if __name__ == "__main__":
    c = BrowserMCP()
    try:
        r = c.call("tabs_list", {"browser_id": 1}, timeout=15)
        print(json.dumps(r, ensure_ascii=False)[:1000])
    finally:
        c.close()
