# 场景操作手册

以下示例只操作导出副本。运行目录必须位于所有 OpenClaw 索引目录之外。

## 对账多个 LanceDB Pro scope

1. 用已安装插件的 stats 命令记录每个 scope 的数量。
2. 分别导出或分页捕获每个非空 scope。
3. 传入全部文件并设置精确总数：

```bash
node bin/openclaw-memory-migrator.js normalize --dry-run \
  --adapter lancedb-pro \
  --input export/global.json \
  --input export/main.json \
  --input export/other-scope.json \
  --expected-total 1533 \
  --output canonical/memory-records.jsonl
```

不要自动容忍 ±1。保留来源侧前后快照，并用证据明确解释并发写入。

## 阅读近似重复审计

审计只给 token-Jaccard 候选对打分，不会对每一对做字符级编辑距离。`n` 条记录的
`pair_space` 是非精确配对数量。`total_candidates` 是可能达到
`--approximate-threshold` 的较小集合。`coverage` 等于
`performed / total_candidates`。已发布的 1,533 条稀疏语料可以在默认
`--max-comparisons`（10000）内完成。

```bash
node bin/openclaw-memory-migrator.js audit --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --require-complete-approximate
```

阅读 `coverage_statement`。`approximate_audit_complete: true` 只表示每个
token-Jaccard 候选对都已评分，不表示计算过编辑距离。覆盖率低于 1 就是未完成：
未评分的候选对不能当作“不是近重复”。只在需要给剩余候选对评分时提高
`--max-comparisons`。

## 手工生产切槽（不会自动执行）

本 CLI 不会修改 `plugins.slots.memory`，不会启用或停用插件，不会重启
OpenClaw，也不会退役后端。没有切槽命令。dry-run 证据审阅之后，由操作者按下面
的清单手工执行。详见 `SKILL.md` 与 `references/operations.md`。

1. 记录备份 SHA、清单 SHA、对账后的数量、已审阅的 Markdown 和召回基线。
2. 确认新旧 dreaming writer 不会同时运行。
3. 在本 CLI 之外启用 memory-core、停用旧 writer、更改唯一 memory slot，并通过
   已核实的服务所有者重启。
4. 确认 Gateway 健康、slot 归属、频道和各 agent 的索引构建。
5. 对比切槽前后关键受管文件是否被排除出自动上下文；另行检索预先选定的事实，
   核对返回路径是否为预期的日记和导入文件。doctor 退出码为 0、索引完成和
   检索命中是三种不同的证据。
6. 运行基线。关键检查失败或未验证时，记录阻塞原因，不要标记切槽成功。
   健康或召回检查失败时，按回滚清单处理。不要让本 CLI 执行回滚、提升或卸载插件。

详见[记忆来源验收](../references/operations.md#memory-provenance-checks)。
已知被隔离的来源内容先不放入暂存，交由所有者审阅，并在对账中记录排除项。
不要通过改 Markdown 内容或直接改数据库来修复信任。

对会返回 `stale: true` 的 OpenClaw 版本，过期索引返回空结果表示**尚未验证**，
不表示文件确实不存在。记录提示，等索引稳定后再查。索引完成也不等于已验证
embedding 服务。`memory status --index` 可能触发重建，不要用于只读预检。
详见 [OpenClaw CLI 文档](https://docs.openclaw.ai/cli/memory)。

## 安全消费机器可读输出

正常 JSON 只写 stdout，警告和错误只写 stderr。调用方需要
`{code,message,next_action,details}` 时添加 `--json-errors`：

```bash
node bin/openclaw-memory-migrator.js audit \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --json-errors >reports/audit.stdout.json 2>reports/audit.stderr.jsonl
```

解析 JSON 前不要合并两个流。

## 分页捕获受限来源

来源分页由操作者负责。读取已安装插件的 `list --help`，固定
scope/limit/offset，保留每页，并在合并后检查 ID 无遗漏、无重复。本工具不会把
分页捕获伪称为官方插件导出。

## 错误到修复动作

- `COUNT_MISMATCH`：重新捕获计数或修正 `--expected-total`。
- `SCOPE_MISSING`：补齐 scope 或清单身份。
- `MANIFEST_INVALID`：重新生成并验证来源清单。
- `AUDIT_INCOMPLETE`：提高 `--max-comparisons`。
- `APPROVAL_INVALID`：重跑 dry-run，并签发新的操作/run 绑定批准。
- `OUTPUT_CONFLICT` / `SYMBOLIC_LINK`：改用新的普通输出路径。

## 隐私红线

不要在 Issue 或聊天中粘贴真实记忆、片段、查询、导出、JSONL、审计文件、截图、
主机名、Agent/频道 ID、私有路径、令牌或备份哈希。使用合成 fixture 复现问题。
