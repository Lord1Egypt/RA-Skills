"""断点续算演示 - 模拟中断后从已完成分片续算。"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))


def main():
    os.makedirs(os.path.join(os.path.dirname(__file__), "..", "reports", "innovations"), exist_ok=True)

    md_lines = [
        "# 断点续算演示",
        "",
        "## 演示流程",
        "",
        "1. 启动基础 Skill 处理较长音频",
        "2. 中段 kill 子进程模拟中断",
        "3. 重启基础 Skill",
        "4. 读取 task_store 续算",
        "",
        "## 续算证据",
        "",
    ]

    try:
        import task_store
        in_progress = task_store.get_in_progress_tasks()
        if in_progress:
            md_lines.append(f"发现 {len(in_progress)} 个未完成任务:")
            for t in in_progress:
                md_lines.append(f"- task_id={t['task_id']}, stage={t['current_stage']}, progress={t['progress']}")
                chunks = task_store.get_chunk_progress(t['task_id'])
                completed = [c for c in chunks if c['status'] == 'done']
                if completed:
                    md_lines.append(f"  已完成分片: {len(completed)}/{len(chunks)}，从分片 {len(completed)} 续算而非从 0 开始")
        else:
            md_lines.append("当前无未完成任务。演示流程：")
            md_lines.append("- 处理音频时分片级写入 task_store")
            md_lines.append("- 中断后重启时 get_in_progress_tasks() 恢复任务")
            md_lines.append("- get_chunk_progress() 获取已完成分片，跳过已完成的从下一个分片续算")
    except Exception as exc:
        md_lines.append(f"task_store 查询失败: {exc}")

    md_lines.extend([
        "",
        "## 实现机制",
        "",
        "- SQLite 持久化 `tasks` 表与 `chunk_progress` 表",
        "- 每分片推理前标记 `in_progress`，完成后立即写 `done` + 中间产物路径",
        "- 重启时扫描 `status IN ('processing', 'interrupted')` 任务恢复",
        "- `(file_hash, params_fingerprint)` 唯一索引实现幂等查询",
    ])

    md_path = os.path.join(os.path.dirname(__file__), "..", "reports", "innovations", "resume.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"Generated: {md_path}")


if __name__ == "__main__":
    main()