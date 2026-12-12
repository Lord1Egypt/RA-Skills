# -*- coding: utf-8 -*-
"""blindbox-3d-workshop 客户端：经命名管道与服务端通信。

被 run.ps1 调用（Agent 宿主的唯一入口契约），
也可独立使用：python client.py status / open ...
"""

from __future__ import annotations

import json
import sys
import time

from multiprocessing.connection import Client

from forge import PIPE_NAME, AUTH_KEY


def call(payload: dict, timeout: float = 900) -> dict:
    """发送请求并等待响应。3D 生成含纹理可能 3~8 分钟，默认超时 15 分钟。"""
    conn = Client(PIPE_NAME, authkey=AUTH_KEY)
    try:
        conn.send(payload)
        return conn.recv()
    finally:
        conn.close()


def is_server_alive() -> bool:
    try:
        resp = call({"action": "status"}, timeout=10)
        return bool(resp.get("ok"))
    except Exception:  # noqa: BLE001
        return False


def main():
    args = sys.argv[1:]
    if not args or args[0] == "status":
        print(json.dumps(call({"action": "status"}), ensure_ascii=False, indent=2))
        return

    if args[0] == "open":
        # client.py open <theme> [--rarity SR] [--seed 42] [--sketch path] [--preview]
        theme = args[1] if len(args) > 1 else "pet"
        rarity = None
        seed = None
        sketch = None
        preview = False
        for a in args[2:]:
            if a.startswith("--rarity"):
                rarity = a.split("=", 1)[1]
            elif a.startswith("--seed"):
                seed = a.split("=", 1)[1]
            elif a.startswith("--sketch"):
                sketch = a.split("=", 1)[1]
            elif a == "--preview":
                preview = True
        resp = call({"action": "open", "theme": theme, "rarity": rarity,
                     "seed": seed, "sketch": sketch, "preview": preview})
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        return

    if args[0] == "collection":
        print(json.dumps(call({"action": "collection"}), ensure_ascii=False, indent=2))
        return

    print("usage: python client.py [status | open <theme> [--rarity R] [--seed N] "
          "[--sketch path] [--preview] | collection]")


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"[client] done in {time.time()-t0:.1f}s", file=sys.stderr)
