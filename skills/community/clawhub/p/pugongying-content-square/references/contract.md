# 输出信封

- stdout：统一 JSON（`status` / `error_code` / `message` / `timestamp` / `request` / `metadata` / `results` / 可选 `cost`），见 `assets/output_envelope.schema.json`。
- `status`：`success` | `empty` | `error` | `dry_run` | `doctor`。
- `results`：`success` 为笔记数组；`empty` / `error` / `dry_run` 为 `null`；`doctor` 为 `[{ ok, checks }]`。
- `status=empty` + `NO_MATCH` 退出码 0（含上游 `data` 为 `null`/`undefined` 的空结果归一化）。
- 退出码分层（0/1/2/3）与完整 `error_code` 表：`references/errors.md`。
- `--version` 只打印纯文本版本号，不走本信封；`--help` 仅写 stderr。
- Create 返回任务 uuid；查询只传该 `id`。
