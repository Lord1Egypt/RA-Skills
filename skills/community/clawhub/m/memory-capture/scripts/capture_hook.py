#!/usr/bin/env python3
"""
memory-capture · process hook（捕获端）

协议：stdio JSON-RPC 2.0，每行一个 JSON 消息（见 PicoClaw 源码
docs/architecture/hooks/hook-json-protocol.zh.md）。

职责（严格单一）：
  收到 runtime_event(kind=agent.turn.end) -> 把本轮 UserMessage/FinalContent
  连同 scope/时间追加到 memory/inbox/turns.jsonl。

不写 MEMORY.md、不摘要、不生成每日笔记——那是 refine_daily.py 的事。
只读、非阻塞、失败隔离：任何异常都吞掉并继续，绝不回 error 影响主流程
（runtime_event 是 notification，无需响应）。
"""
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

# ---------- 可配置项（环境变量，来自 config hooks.processes.*.env） ----------
# 默认收全部频道；如需只收某几个，设 MEMORY_CAPTURE_CHANNELS="weixin,qq,wecom,dingtalk,feishu"
CHANNEL_FILTER = os.environ.get("MEMORY_CAPTURE_CHANNELS", "").strip()
# 相对脚本位置自推断工作区（<WS>/skills/memory-capture/scripts/ 上溯到 <WS>）
# 不再写死本机路径；env 仍可覆盖，便于多工作区/非标准布局。
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(SKILL_DIR))


def resolve_path(path, root):
    """env 路径白名单式校验：规范化后必须落在 root 内，越界返回 None。

    env 是外部输入，open() 前先做边界校验，避免污点流直连文件写入（TT2）。
    与 refine_daily.py 不同：hook 不崩溃、不写错地方，越界只返回 None 由调用方 log 并禁用写入。
    """
    try:
        root_abs = os.path.abspath(root)
        p = os.path.abspath(os.path.expanduser(str(path)))
        if p == root_abs or p.startswith(root_abs + os.sep):
            return p
    except Exception:
        pass
    return None


_raw_inbox = os.environ.get("MEMORY_CAPTURE_INBOX", os.path.join(WS, "memory/inbox/turns.jsonl"))
INBOX = resolve_path(_raw_inbox, os.path.join(WS, "memory"))
if INBOX is None:
    sys.stderr.write("[memory-capture] MEMORY_CAPTURE_INBOX 越界（必须在 <WS>/memory 内），禁用捕获\n")
    sys.stderr.flush()
MAX_BYTES = int(os.environ.get("MEMORY_CAPTURE_MAX_BYTES", str(5 * 1024 * 1024)))
CST = timezone(timedelta(hours=8))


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
    if INBOX is None:
        return False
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
        return True
    except Exception as e:
        log("append_inbox failed: %r" % e)
        return False


def handle_runtime_event(params):
    if not isinstance(params, dict):
        return
    kind = params.get("kind") or ""
    if kind not in ("agent.turn.end", "turn_end"):
        return
    scope = params.get("scope") or {}
    payload = params.get("payload") or {}
    if not isinstance(scope, dict):
        scope = {}
    if not isinstance(payload, dict):
        payload = {}

    channel = scope.get("channel") or ""
    if CHANNEL_FILTER:
        allowed = {c.strip() for c in CHANNEL_FILTER.split(",") if c.strip()}
        if allowed and channel not in allowed:
            return

    user_msg = payload.get("UserMessage") or ""
    final = payload.get("FinalContent") or ""
    # 过滤掉纯工具轮/空轮，不记噪音
    if not user_msg and not final:
        return

    rec = {
        "ts": now_iso(),
        "channel": channel,
        "chat_id": scope.get("chat_id") or "",
        "sender_id": scope.get("sender_id") or "",
        "session_key": scope.get("session_key") or "",
        "turn_id": scope.get("turn_id") or "",
        "status": payload.get("Status") or "",
        "iterations": payload.get("Iterations") or 0,
        "user": user_msg,
        "final": final,
    }
    append_inbox(rec)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        method = msg.get("method") or ""
        rid = msg.get("id")

        if method == "hook.hello":
            # 握手必须成功，否则 hook 进程被终止。声明 observe 能力。
            resp = {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"ok": True, "name": "memory-capture"},
            }
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        if method == "hook.runtime_event":
            # notification（无 id）：无需响应，只做副作用
            try:
                handle_runtime_event(msg.get("params") or {})
            except Exception as e:
                log("handle_runtime_event error: %r" % e)
            continue

        # 其它方法（shutdown 等）不处理，不回错，保持静默
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log("fatal: %r" % e)
        sys.exit(0)
