#!/usr/bin/env python3
"""MOSS-Live 1.1 连通性自检 / 最小会话脚本。

用法：
  pip install websockets
  export MOSS_API_KEY=...           # Windows PowerShell: $env:MOSS_API_KEY="..."

  python ws_smoke.py --dry          # 只探测握手，不需要 Key 也能跑，看 401/403 判断链路
  python ws_smoke.py                # 建会话 → 打印事件 → 正常挂断 → 打印 usage
  python ws_smoke.py --greeting     # 额外让模型主动播报一句（会产生真实计费/限免额度）
  python ws_smoke.py --model moss-live-1.1-2026-12-03   # 用快照 ID 复现固定版本

注意：脚本会建立真实连接，计费从 session_attached 开始；默认 2 秒内主动挂断。
"""

import argparse
import asyncio
import inspect
import json
import os
import sys

try:
    import websockets
except ImportError:
    sys.exit("缺少依赖：pip install websockets")

DEFAULT_HOST = "api.mosi.cn"
CONFIG_NAME = ".moss_live_session.json"


def log(*a):
    print(*a, flush=True)


def resolve_key(explicit=None):
    """凭据优先级：命令行 > 环境变量 > 项目 .env。"""
    if explicit:
        return explicit
    key = os.environ.get("MOSS_API_KEY", "").strip()
    if key:
        return key
    env_path = os.path.join(os.getcwd(), ".env")
    if os.path.isfile(env_path):
        for line in open(env_path, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if line.startswith("MOSS_API_KEY"):
                return line.split("=", 1)[-1].strip().strip("'\"")
    return ""


def connect_factory():
    """兼容 websockets 新旧版本的头部参数名。"""
    try:
        from websockets.asyncio.client import connect as _c
    except Exception:  # websockets < 13
        from websockets.client import connect as _c
    params = inspect.signature(_c).parameters
    hdr_kw = "additional_headers" if "additional_headers" in params else "extra_headers"
    return _c, hdr_kw


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", help="MOSS API Key（默认读 MOSS_API_KEY / .env）")
    ap.add_argument("--host", default=os.environ.get("MOSS_HOST", DEFAULT_HOST))
    ap.add_argument("--model", default="moss-live-1.1")
    ap.add_argument("--dry", action="store_true", help="只做握手探测，不发事件")
    ap.add_argument("--greeting", action="store_true", help="让模型主动播报一句话（真计费）")
    ap.add_argument("--hold", type=float, default=2.0, help="attach 后保持若干秒再挂断")
    ap.add_argument("--language", default="zh", help="reply_language，默认 zh")
    args = ap.parse_args()

    connect, hdr_kw = connect_factory()
    url = f"wss://{args.host}/v1/realtime?model={args.model}"
    if args.dry:
        url = url  # 同样走握手，只是不带/带可选的无效头

    key = resolve_key(args.key)
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    log(f"→ {url}")
    if not key and not args.dry:
        log("✗ 未找到 MOSS_API_KEY（环境变量或 .env），只允许 --dry 探测")
        return 2

    kwargs = {hdr_kw: headers, "max_size": None, "ping_interval": None}
    try:
        ws = await connect(url, **kwargs)
    except Exception as exc:  # 401/403 等握手失败
        status = getattr(getattr(exc, "response", None), "status_code", None)
        log(f"✗ 握手失败：{type(exc).__name__} status={status} {exc}")
        if status in (401, 403):
            log("  → 端点可达，鉴权被拒：检查 Key 是否正确、是否放错到 query、Key 是否被禁用")
        elif status is None:
            log("  → 可能是网络/代理问题：api.mosi.cn 与 api.moss.cn 同 IP，可 -h api.moss.cn 重试")
        return 1

    log("✓ 握手成功（WebSocket 已建立）")
    if args.dry:
        await ws.close()
        log("✓ --dry 结束：端点与鉴权头链路正常")
        return 0

    session_id = None
    usage = None
    try:
        await ws.send(json.dumps({"action": "attach_session", "session_id": None}))

        async def pump(deadline_events):
            nonlocal session_id, usage
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=15)
                if isinstance(raw, bytes):
                    log(f"  [binary] {len(raw)} bytes")
                    continue
                msg = json.loads(raw)
                name = msg.get("action", "?")
                data = msg.get("data") or msg
                brief = {k: data[k] for k in ("error", "session_id", "code", "reason", "text", "status") if k in data}
                log(f"  ← {name} {json.dumps(brief, ensure_ascii=False)[:200]}" if brief else f"  ← {name}")
                if name == "session_attached":
                    session_id = data.get("session_id")
                    log(f"    session_id={session_id} memory_scope={data.get('memory_scope')} delegation={data.get('delegation')}")
                    deadline_events.set()
                elif name == "session.closed":
                    usage = data.get("usage")
                    return

        ev = asyncio.Event()
        pump_task = asyncio.create_task(pump(ev))
        await asyncio.wait_for(ev.wait(), timeout=20)

        await ws.send(json.dumps({"action": "session.update", "session": {"reply_language": args.language}}, ensure_ascii=False))
        if args.greeting:
            await ws.send(json.dumps({
                "action": "response.create",
                "event_id": "smoke-greeting",
                "response": {"speech": "你好，这是一条 MOSS-Live 连通性自检播报。", "interrupt": True},
            }, ensure_ascii=False))
        await asyncio.sleep(args.hold)

        await ws.send(json.dumps({"action": "session.close"}))
        try:
            await asyncio.wait_for(pump_task, timeout=8)
        except asyncio.TimeoutError:
            log("  ! 未在 8 秒内收到 session.closed（用量不可记为 0）")
    finally:
        try:
            await ws.close()
        except Exception:
            pass

    log("✓ 会话已关闭")
    if usage:
        log(f"  usage: {json.dumps(usage, ensure_ascii=False)}")
        with open(os.path.join(os.getcwd(), CONFIG_NAME), "w", encoding="utf-8") as fh:
            json.dump({"session_id": session_id, "usage": usage}, fh, ensure_ascii=False, indent=2)
        log(f"  已写入 {CONFIG_NAME}（可删，不含任何密钥）")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
