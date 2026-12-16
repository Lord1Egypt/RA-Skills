# 旧会话批量归档（从 mindvault 蒸馏 · 2026-12-14）

## 背景

2026-12-14 把 `sessions.bak`（10 session / 92 条）与 `sessions.bak2`（23 session / 893 条）
归档到 `<workspace>/archive/`。当时用的是第三方技能 `mindvault-agent-memory`（clawhub v1.2.6）
的转换层 + 归档器。为避免"第三方技能升级覆盖自定义逻辑"，2026-12-14 把用到的部分
**蒸馏进本技能 `scripts/`**，随后删除 `mindvault-agent-memory` 技能。

蒸馏原则：**只保留 PicoClaw 用得到的 openclaw 链路，不 fork 整包、不依赖上游**。
- 砍掉 marvis / workbuddy / snapshot_sync_check 等无关分支（原 `archive_export.py` 1284 行 → 蒸馏版约 810 行）
- 输出格式保持 v3.1 逐字节兼容（已验证 985 条语义一致）
- 修掉上游 `list(set(...))` 跨进程哈希顺序不稳定的问题 → `dict.fromkeys` 保序去重

## 组成与数据流

```
sessions.bak/*.jsonl ┐
                     ├─ collect(key)：合并 + 按 created_at 排序 + 去重
sessions.bak2/*.jsonl┘              ↓
                        <stage>/<key>/merged.jsonl  （PicoClaw 扁平格式）
                                    ↓ picoclaw_to_mindvault.py
                        <stage>/<key>_conv/*.jsonl  （mindvault openclaw 嵌套格式）
                                    ↓ mv_archive_export.py openclaw
                        <archive>/<conv-label>/<label>_<date>_rounds-xxxx-xxxx.jsonl
                                  + _index.json
                                    ↓ rebuild_unified
                        <archive>/_index_unified.json  （全局汇总）
```

每个 key 独立成一个对话目录（独立 conv-label），避免多会话混进同一轮次序列。
空 session（0 条消息）跳过。

## 字段映射（PicoClaw → openclaw，转换层）

PicoClaw 的 `sessions/*.jsonl` 是扁平结构，mindvault `openclaw` 模式期望 OpenClaw
嵌套结构；直接跑会被 `type != message` 全过滤成 0 条。`picoclaw_to_mindvault.py` 包装：

- 包裹：加 `{type:"message", message:{...}}`
- 时间：`created_at` → `timestamp`
- 内容：纯字符串 `content` → `content:[{type:"text",text}]`
- 思考：`reasoning_content` → `thinking` 片段
- 工具调用：`tool_calls`（OpenAI `function.name/arguments`）→ `toolCall` 片段，JSON 字符串还原成 dict
- 工具结果：`role:"tool"` + `tool_call_id` → `role:"toolResult"` + `toolResult` 片段

## 归档输出格式（v3.1，逐字节兼容上游）

- 每 15 轮一个 jsonl 分片；文件名 `<label>_<date>_rounds-<起>-<止>.jsonl`，
  date 取该批最后一条消息日期，rounds 用实际包含的轮次范围（非固定窗口边界）
- 每条消息带 ISO 8601 GMT+8 `timestamp`（缺原始时间时继承上一条，标 `ts_inherited`）
- user 消息 100% 逐字保留；agent 消息五维度（推理/回复/工具调用/关键参数/经验标记），
  回复 >500 字截断到最近段落边界并标 `content_truncated`；tool 消息仅留工具名+关键参数+路径+URL+错误摘要
- 每个对话目录有 `_index.json`（total_rounds/total_messages/total_files/time_span/files[]）
- 全局 `_index_unified.json` 用**本地自定义 schema**（非上游 `type:global_index`）：
  - 顶层：`source` / `archived_at` / `conversation_count` / `total_entries` / `conversations[]`
  - 每项：`{label, files, entries, rounds, span}`，分别取自各 `_index.json` 的
    `total_files` / `total_messages` / `total_rounds` / `time_span`

## 日常用法

```bash
cd /vol3/1000/workspace/skills/memory-capture/scripts

# 预演：只统计不写盘（先确认 key 数/消息数/label 是否正确）
python3 archive_picoclaw_sessions.py --all --dry-run

# 全量归档（清掉旧目录里不属于本次的对话，重建统一索引）
python3 archive_picoclaw_sessions.py --all --clean

# 只归档指定 key
python3 archive_picoclaw_sessions.py --keys sk_v1_abc123 agent_cron-xxx-<uuid>

# 换来源 / 归档根（默认 workspace=sessions.bak+sessions.bak2 → archive/）
python3 archive_picoclaw_sessions.py --all \
  --src sessions.bak --src sessions.bak2 \
  --archive /vol3/1000/workspace/archive
```

读归档为 Markdown：
```bash
python3 mv_jsonl_to_md.py <archive>/<label>/<分片>.jsonl -o readable.md
```

## 自校验（`--verify`）

归档写完（或任何时候怀疑数据）跑一次只读校验，不写盘：

```bash
python3 archive_picoclaw_sessions.py --verify
# 可指定其它归档/来源：--archive <dir> --src <dir> --src <dir>
```

检查项（任何一条失败 `ok=false`，退出码非 0）：
1. 每个 `<label>/` 有 `_index.json`，`files[]` 数量与实际 `*.jsonl` 分片数一致
2. 每个分片逐行可解析（坏行报错）、`role ∈ {user,agent,tool,system}`、`timestamp` 为 ISO 8601 GMT+8
3. 分片实际行数与 `_index.json` 里对应 `entries` 一致；各分片合计 == `total_messages`
4. 统一索引 `_index_unified.json` 与「按各 `_index.json` 实算重建」的 `conversation_count`/`total_entries`/每项字段完全一致；无孤儿项、无缺项
5. 来源可追溯：来源目录里每个非空 key 复算 `collect()` 后，归档目录必须存在对应 `<label>/`（缺目录/来源非空但归档 0 条会报 mismatch）

输出 JSON：`{ok, conversations, total_entries, errors[], warnings[], trace{checked,mismatch[]}, detail[]}`。
- `errors` 为硬失败（结构/计数/索引不一致/坏行/非法 role/孤儿或缺失 label）
- `warnings` 为软提示（时间戳格式异常等）

**负向测试已验证**：故意注入坏行、非法 role、条数不符、总数不符、统一索引计数错/缺项/字段不一致、时间戳格式错、来源缺归档目录——全部被精准捕获。


## 踩坑（重点，别重新踩）

1. **cron 会话 label 撞车**：13 个 `agent_cron-ee1dba57...` session 前缀全相同。
   最初 `conv_label = key[:12]` → 全被截成 `qq-agent_cron-e`，挤进同一目录、`_index.json` 失真。
   修法：agent_cron 的 label 取 session uuid 前 8 位（`qq-cron-<uuid8>`），28 个 label 全唯一。
2. **双源同名 session 不能只留一份**：5 个 session 在 bak / bak2 同名但内容**零重叠**——
   会话被 proactive compression 滚动压缩过，bak 是早期片段、bak2 是之后片段。
   必须按时间排序合并去重归档，只留新的一份会丢数据。
3. **去重签名**：`(role, content, created_at, tool_call_id)` 四元组，避免同一条被合并两次。
   排序用稳定排序：缺 `created_at` 的继承前一条时间。
4. **消息数 ≠ 轮次数**：如某 session 193 条只有 2 轮，是源数据 user 发言被压缩的结果，
   非转换丢数据；按 user 消息计数轮次即可。
5. **空 session**：0 字节 jsonl 跳过，不计入归档，否则 label 空壳污染索引。
6. **统一索引 schema 不一致**：上游 `_write_unified_index` 写 `type:global_index`，
   本地磁盘那份是精简版。蒸馏版按本地 schema 重写，`source` 在无显式传参时保留盘上原值，
   避免中间调用（extract_openclaw 内部）把来源描述清空。
7. **可复现性**：上游 `list(set(files))` / `list(set(urls))` 跨 PYTHONHASHSEED 顺序不稳，
   导致同一批数据两次归档 jsonl 字节不同。蒸馏版改 `dict.fromkeys` 保序去重，
   已验证不同 hashseed 下全量生成完全一致。

## 验证记录（2026-12-14）

- 全量 28 keys → 27 归档 + 1 空跳过，985 条，与磁盘现状会话数/条目数完全一致
- 逐文件比对：27 个 jsonl，规范化（urls/files set 排序）后**零语义差异**
- 修改保序去重后：`PYTHONHASHSEED=1` 与 `=99` 两次全量生成 27 文件 md5 全一致
- 普通会话与 cron 会话各抽样、逐字节一致（改保序前）；改后语义一致且可复现
- md 渲染：minimal 风格正常输出 user/agent 消息与推理

## 与其他记忆方案的分工

- 本归档 = **全量逐字留底**（防失忆，含工具调用细节），按需手动跑
- `memory-capture` 三段式 = 每日 cron 自动语义提炼到每日笔记（hook 捕获 → agent 审核 → 渲染）
- 两者目标不同但重叠：不要对同一批数据同时写、重复记。日常靠每日笔记，归档按需。
