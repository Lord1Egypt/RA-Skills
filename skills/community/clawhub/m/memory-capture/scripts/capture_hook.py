#!/usr/bin/env python3
"""
memory-capture · process hook（捕获端）

协议：stdio JSON-RPC 2.0，每行一个 JSON 消息（见 PicoClaw 源码
docs/architecture/hooks/hook-json-protocol.zh.md）。

职责（严格单一）：
  收到 runtime_event(kind=agent.turn.end) -> 把本轮 UserMessage/FinalContent
  连同 scope/时间追加到 inbox（路径由安装时 env 指定）。

不写 MEMORY.md、不摘要、不生成每日笔记——那是 refine_daily.py 的事。
只读、非阻塞、失败隔离：任何异常都吞掉并继续，绝不回 error 影响主流程
（runtime_event 是 notification，无需响应）。
"""
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

import _paths

# ---------- 可配置项（环境变量，安装时由 agent 一次性写入 hook 的 env） ----------
# 默认收全部频道；如需只收某几个，设 MEMORY_CAPTURE_CHANNELS="weixin,qq,wecom,dingtalk,feishu"
CHANNEL_FILTER = os.environ.get("MEMORY_CAPTURE_CHANNELS", "").strip()
MAX_BYTES = int(os.environ.get("MEMORY_CAPTURE_MAX_BYTES", str(5 * 1024 * 1024)))
CST = timezone(timedelta(hours=8))

# 配置项缺失/错误：stderr 明确提示 + 非 0 退出（不推断、不修正、不静默兜底）
P = _paths.load_or_exit()
INBOX = P.inbox


def now_iso():
    return datetime.now(CST).isoformat(timespec="milliseconds")


def log(msg):
    # 写到 stderr，gateway 会收集；绝不能写 stdout（stdout 是 JSON-RPC 通道）
    try:
        sys.stderr.write("[memory-capture] %s\n" % msg)
        sys.stderr.flush()
    except Exception:
        pass


def append_inbox(rec):
    """追加一条到 inbox；带简单体积上限保护（超过就轮转）。"""
    try:
        d = os.path.dirname(INBOX)
        if d and not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
        # 轮转：超大时改名备份，避免无限增长
        try:
            if os.path.exists(INBOX) and os.path.getsize(INBOX) > MAX_BYTES:
                os.replace(INBOX, INBOX + ".%d" % int(time.time()))
        except Exception:
            pass
        with open(INBOX, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
    except Exception as e:
        log("append_inbox failed: %r" % e)


def handle_event(params):
    p = params or {}
    scope = p.get("scope") or {}
    if scope.get("channel") and CHANNEL_FILTER:
        allow = {x.strip() for x in CHANNEL_FILTER.split(",") if x.strip()}
        if allow and scope.get("channel") not in allow:
            return
    payload = p.get("payload") or {}
    user = payload.get("UserMessage") or ""
    final = payload.get("FinalContent") or ""
    if not user and not final:
        return
    rec = {
        "ts": now_iso(),
        "channel": scope.get("channel") or "",
        "chat_id": scope.get("chat_id") or "",
        "session_key": scope.get("session_key") or "",
        "turn_id": scope.get("turn_id") or "",
        "user": user,
        "final": final,
    }
    append_inbox(rec)


def _reply(rpc_id, result):
    sys.stdout.write(json.dumps({
        "jsonrpc": "2.0", "id": rpc_id, "result": result
    }, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        method = msg.get("method")
        rpc_id = msg.get("id", 0)
        if method == "hook.hello":
            _reply(rpc_id, {"ok": True, "name": "memory-capture",
                            "modes": ["observe"]})
        elif method == "hook.runtime_event":
            handle_event(msg.get("params") or {})
            # runtime_event 是 notification，无需响应
        elif method == "shutdown":
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
