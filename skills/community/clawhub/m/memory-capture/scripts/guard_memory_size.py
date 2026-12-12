#!/usr/bin/env python3
"""
memory-capture · MEMORY.md 容量守护检查

只做一件事：检查 MEMORY.md 大小，超过阈值就输出「需要摘要」的信号。
不摘要、不推送、不改任何文件（推送交给 cron 的 agent_turn 让 agent 处理）。

退出码 / 输出约定（供 cron agent 判断）：
  stdout 第一行：OK | OVER
  OK   <bytes> <limit>   -> 正常，无需动作
  OVER <bytes> <limit>   -> 超限，agent 应推送提醒摘要 MEMORY.md

用法：
  python3 guard_memory_size.py            # 默认 20*1024 字节
  python3 guard_memory_size.py --limit 20480
  python3 guard_memory_size.py --json
"""
import argparse
import json
import os
import sys

# 从 <WS>/skills/memory-capture/scripts/guard_memory_size.py 上溯 4 级到 <WS>
DEFAULT_WS = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_MEM = os.path.join(DEFAULT_WS, "memory/MEMORY.md")
DEFAULT_LIMIT = 20 * 1024  # 20 KB


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=os.environ.get("MEMORY_CAPTURE_MEM", DEFAULT_MEM))
    ap.add_argument("--limit", type=int,
                    default=int(os.environ.get("MEMORY_CAPTURE_LIMIT", DEFAULT_LIMIT)))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        size = os.path.getsize(a.path)
    except FileNotFoundError:
        size = 0
    over = size > a.limit
    status = "OVER" if over else "OK"

    if a.json:
        print(json.dumps({
            "status": status,
            "path": a.path,
            "bytes": size,
            "limit": a.limit,
            "over": over,
            "need_summary": over,
        }, ensure_ascii=False))
    else:
        print("%s %d %d" % (status, size, a.limit))
        if over:
            kb = size / 1024.0
            print("MEMORY.md 已达 %.1f KB（阈值 %d KB），建议摘要精简。" %
                  (kb, a.limit // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
