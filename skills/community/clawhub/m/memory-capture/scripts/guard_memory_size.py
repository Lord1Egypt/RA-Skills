#!/usr/bin/env python3
"""memory-capture · MEMORY.md 容量守护检查。

只做一件事：检查 agent 实际加载的 MEMORY.md 大小，超过阈值输出「需要摘要」信号。
不摘要、不推送、不改任何文件（推送交给 cron 的 agent_turn 让 agent 处理）。

路径来自安装时 env（不推断、不回退）：
  MEMORY_CAPTURE_WORKSPACE / MEMORY_CAPTURE_MEMORY_DIR

退出码 / 输出约定（供 cron agent 判断）：
  stdout 第一行：OK | OVER
  OK   <bytes> <limit>   -> 正常，无需动作
  OVER <bytes> <limit>   -> 超限，agent 应推送提醒摘要 MEMORY.md

用法：
  python3 guard_memory_size.py [--json] [--limit N]
"""
import argparse
import json
import os
import sys

import _paths

DEFAULT_LIMIT = 20 * 1024  # 20 KB

P = _paths.load_or_exit()
DEFAULT_MEM = P.memory_file


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=DEFAULT_MEM)
    ap.add_argument("--limit", type=int,
                    default=int(os.environ.get("MEMORY_CAPTURE_LIMIT", DEFAULT_LIMIT)))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    # --path 是显式覆盖；仍须在 memory 边界内（不静默修正）
    try:
        _paths._ensure_under(os.path.normpath(a.path), P.memory_dir, "capacity_check_path")
    except _paths.ConfigError as e:
        sys.stderr.write(str(e) + "\n")
        return 2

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
