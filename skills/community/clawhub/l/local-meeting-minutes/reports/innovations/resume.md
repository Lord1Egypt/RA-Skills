# 断点续算演示

## 演示流程

1. 启动基础 Skill 处理较长音频
2. 中段 kill 子进程模拟中断
3. 重启基础 Skill
4. 读取 task_store 续算

## 续算证据

task_store 查询失败: No module named 'task_store'

## 实现机制

- SQLite 持久化 `tasks` 表与 `chunk_progress` 表
- 每分片推理前标记 `in_progress`，完成后立即写 `done` + 中间产物路径
- 重启时扫描 `status IN ('processing', 'interrupted')` 任务恢复
- `(file_hash, params_fingerprint)` 唯一索引实现幂等查询