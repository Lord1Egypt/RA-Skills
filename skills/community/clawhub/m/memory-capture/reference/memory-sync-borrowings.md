# memory-sync 技能：可借鉴设计清单

> 来源：`skills/agent-memory-sync/`（上游 Memory Sync v1.0.3，MIT-0，Wildprogrammer）。该技能已按用户决定删除，本文是删除前提炼的**未被抄走**的设计思想存档。
> 已抄走的部分在 `skills/memory-capture/reference/review-rules.md`（质量门槛/默认丢弃/状态类保留/合并/reason 枚举/S1-S4 分级/脚本-agent 分工/decisions 格式），本文**不重复**那些内容，只收其余值得借鉴的点。
> 说明：这是"设计思想 + 可复用细节"的摘录，不等于照搬整套 Obsidian+Git 架构。标注【可用】的是对 PicoClaw 现有记忆体系有直接参考价值的。

---

## 1. 【可用】原始证据先策展、再审核，绝不直接索引原始会话

上游做法：
- 拒绝直接把 `.dreams/session-corpus` 和 `main/sessions/*.jsonl` 当记忆源。
- 当会话里出现高价值片段时，先把该行 + 邻近上下文**策展**成一个稳定的 Obsidian 证据块（`Sources/openclaw/evidence/<device>/YYYY-MM-DD.md`），带 `Original evidence` 链接，然后像普通候选一样进 review。
- 策展块**不放进** daily 目录（daily 目录会被每日副本重建覆盖）。

为什么值得抄：原始会话是易变、会被压缩/轮转的（PicoClaw 的 `sessions/*.jsonl` 正是如此，完整历史已迁到 `state/evolution/task-records.jsonl`）。直接索引原始流会随压缩断裂；先固化成带锚点的稳定证据块，审核和回溯都可靠。

落地要点：**证据层与记忆层分离**——原始归档"先存不改"，晋升为记忆前先固化成带来源链接的稳定块，再交给 agent 审核。质量门禁只管"是否晋升"，不阻止"原始归档"。

---

## 2. 【可用】三层过滤：硬黑名单 / 软黑名单 / 高价值放行

上游用三层正则决定哪些片段进入 review pack（`config/filters.json`）：

| 层 | 作用 | 行为 |
|---|---|---|
| `hard_blacklist_patterns` | 明确的噪音（self-check/subagent context/dry-run/自检/闲聊） | 直接丢弃，**除非**文本同时是显式 process memory |
| `soft_blacklist_patterns` | 常规状态/日志词（heartbeat/心跳/gateway/Redis/运行正常/无错误/逾期N天/Candidates: N/Coverage:/latest-pack 等） | **仅当没有高价值信号时**才丢弃 |
| `high_value_patterns` | 成功/修复/验证通过/失败/超时/报错/部署/模型/兜底/改成/经验/教训/需要用户确认… | 即使文本含状态词也**放行进入 review pack** |

关键设计：**软黑名单 + 高价值放行**成对出现——"运行正常"通常丢，但若同段有"超时后改成 X 修复"，高价值词命中就保留。避免一刀切误杀。上游还强调：`_meta.coverage.high_value_skipped` 非零时要人工查 skipped，说明过滤器可能需针对用户风格调优。

---

## 3. 【可用】触发词自动检索 + 命中强化 + 用进废退

上游 `Trigger Logic`：
- 触发词**本身不自动运行技能**，只是"激活信号"。必须先由 agent/用户决定查记忆，再用 `trigger check`（只读）/ `trigger hit`（唯一更新命中计数的命令）做诊断和强化。
- 规则：**每个记忆每 24 小时只算一次有效命中**（`HIT_COOLDOWN_HOURS`）。
- 需要**强关键词证据**才算匹配；检测"单一触发词反复刷"的噪音并降级/移除弱记忆。
- 触发词表（中英日）：记得、记忆、回忆、上次、之前、以前、曾经、历史、背景、上下文、仔细想想、想起来、记录、复盘、经验、remember、memory、recall、previous、last time、context、覚えて。
- 落地方式：把"触发词 → 查记忆"的规则写进各 agent 的**持久规则文件**（AGENTS.md / CLAUDE.md 等），不是假设所有 agent 都有同一套结构。
- 查询用**用户实际关键词短语**，不是整段聊天记录；记忆检索失败要如实告知，再用内置记忆兜底。

配合 Retention：S1→S4 靠命中晋升；记忆因"不用"而过期（TTL），不是永久堆积——"记住优先，用进废退"。

---

## 4. 【可用】关键词提取分层 + 隐私屏蔽模式

上游 `config/keywords.json` 的分类思路（检索质量的关键）：

- `generic_words`（停用词）：英文虚词 + 中文泛词（问题/这个/那个/文件/系统/功能/内容/命令/执行/查看/现在/可以/需要/已经/结果/使用…）+ memory/sync/记忆/同步/上次/之前。提取关键词时先剔除，避免"问题""文件"这种零信息量词污染索引。
- `broad_context_keywords`（宽泛上下文词）：api/git/github/index/json/md/python/skill/trigger——信号弱，仅作辅助。
- `domain_phrases`（领域短语）：memory-sync/记忆同步/用进废退/单一索引/触发词/命中冷却/永久记忆/反作弊…——**优先提取**，是真正可检索的实词。
- `blocked_keyword_patterns`（隐私/噪音屏蔽）：UUID、绝对路径（`^[a-z]:[\\/]` 或含 `/`、`\` 的路径）、`api_key|secret|token|password|passwd|...`。**防止把密钥、裸机器路径写进可移植 frontmatter。**

中文检索增强：自然语言查询（如"小红书攻略提分"）会扩展成 n-gram 和关键词提示，仍能匹配到只标了"小红书""攻略"的记忆。

另：生成 profile/context 时过滤低信号标签（代词、通用文件名、宽泛技术词、触发词），不让它们变成"活跃项目"结论。

---

## 5. 【可用】蒸馏信号分级映射（来源可信度 → 记忆等级）

上游 `OpenClaw Distilled Import` 的优先级映射，体现"不同来源可信度不同"：

```
MEMORY.md 晋升条目        -> S4
dreaming/deep 候选        -> S3
dreaming/rem 可能长期真相 -> S3
short-term-recall 高分/被召回 -> S2/S3
策展的高价值会话证据       -> S2
普通 daily 片段           -> S1
```

导入记录附带溯源字段：`candidate_origin / candidate_uid / openclaw_score / openclaw_confidence / openclaw_recall_count / openclaw_daily_count / openclaw_grounded_count / ...`。借鉴点：**分级不仅看内容质量，也看信号来源强度**，并保留可追溯的评分/召回元数据。

---

## 6. 【可用】多设备 contributor / publisher 模型 + 路径可移植

上游 `Multi-Device Model`：**多贡献者、单发布者**。

- 每台机器是 contributor，有稳定 `MEMORY_SYNC_DEVICE_ID`；只写自己设备分区 `Sources/<agent>/<lane>/<device_id>/`，互不覆盖同一天文件。
- 一台 publisher 读所有证据、审核、重建索引、发布全局可读层（Dashboard/Context/Memories）。
- 机器 JSON（索引/审核/cache/path-map）是**本地状态、可重建**，不依赖 Git merge；不把机器 JSON 当跨设备真相。
- 可移植文件**不写裸绝对路径**（`C:\Users\...` / `/home/...`），用 `source_uri` + `${OPENCLAW_WORKSPACE}` 风格路径提示。
- 与 PicoClaw 刚做的"零硬编码、由 `__file__` 推断路径"改造方向一致——可移植性靠"运行时推断/占位符"，不靠写死。

---

## 7. 可恢复清理 + Git 冲突不静默覆盖

- 清理默认 `trash`：把无引用的 Obsidian 副本移到 `.memory-sync/trash`，可恢复；永久删除需显式 `MEMORY_SYNC_CLEANUP_MODE=delete`。且只删副本、只在发布机上、只在无索引引用时。
- Git：push 默认关闭（`GIT_PUSH_ENABLED=true` 才开，且发布前确认仓库可见性）；冲突时**停下报告、交用户决定**，禁止 `git merge --ours` 或静默覆盖。
- 隐私边界（PR 级）：不把 API key/password/私钥/受监管数据/机密客户资料作为长期记忆；vault 和含它的 Git 仓库按敏感数据处理。

---

## 8. 【可用】agent 交接摘要（handoff）作为记忆输入

上游 `Agent Handoff Ingest`：
- 脚本**读不到隐藏聊天历史**，要同步当前会话，必须由活跃 agent 写一份**显式交接摘要**再 `ingest <agent> --stdin`。
- 好的交接摘要应含：决策、被纠正的假设、失败的尝试、成功的命令/步骤、改过的文件、用户偏好/约束、未决问题、指向生成文件的源链接。
- 写入 `Sources/<agent>/handoffs/...`，索引只留紧凑摘要 + `source_file`/`source_anchor` 回指原文。
- 中文/混合语言在 Windows 上用 `--file handoff.md` 而非 stdin（PowerShell 管道会把非 ASCII 变 `?`）。

借鉴点：**让 agent 主动产出结构化交接摘要**，比让脚本去猜/去读压缩会话更可靠。

---

## 9. 【可用】稳定记忆页命名 + profile 证据加权

- 记忆页文件名用 **ID-only**（`memory_001.md`），不用长标题/标点/emoji，避免 Obsidian/Git/跨平台因标题重命名而断链。
- Profile 是**证据加权**的：USER.md 和显式配置权重最高，S3/S4 和命中晋升强权重，S1/S2 弱近期上下文；**没有证据引用的 profile 声明不当作真相**。
- shared context 用比全量索引更严的快照：S1 只在 Obsidian 可搜，不进 adapter context，直到被蒸馏/强化/升级。

---

## 10. 【可用】Skill 路由索引（按任务类别路由，不平铺）

上游 `Agent Skill Routing Index`——`skills sync` 生成的是**路由索引**而非平铺清单：

- 先按任务类别路由，再在类别内比较候选 skill 的适配度和排除规则；不替代各 skill 自己的 SKILL.md，选中后仍须读全文再执行。
- 输出固定分节：`快速路由` / `分类匹配指南` / `冲突处理规则` / `完整 Skill 清单` / `质量问题`。
- 路由记录字段：`identity / primary_category / related_categories / use_when / avoid_when / specificity / routing_status / routing_confidence / routing_source / routing_reviewed_sha256`。
- **只审核** `pending_review` / `needs_review` / 低置信条目；sha256 未变就保留已确认路由；**不编造排除规则**（skill 没写边界就留空 `avoid_when`）；新类别只在现有稳定类别装不下且有复用价值时才加。

呼应：与 PicoClaw 本轮"技能 description 每轮注入、要短"的机制一致——路由索引是"先选类别再选 skill"，可减少对全量 skill 详情的依赖。

---

## 11. Codex 对话专项审核规则（tool call/output 怎么处理）

上游 `Codex Conversation Review Rules`：
- 归档源保持不变；**不把原始 tool call/tool output 块单独晋升为记忆**。
- 但 tool output 可作证据：当它证明了一个决策/失败/修复/路径/命令/验证结果时，保留其关键信息。
- `environment_context` / `AGENTS.md instructions` / `subagent_notification` 通常忽略，除非用户明确改了持久规则或含具体 review finding。
- 编码损坏文本通常丢弃，但可读部分含明确决策/修复/教训时保留。
- 一个任务倾向合并成一条结果型记忆，但产生多个**可复用**教训时可拆分。
- 进度播报通常不是记忆，除非记录了已验证的状态变化/失败路径/用户可见决策。

---

## 12. 只读诊断：改规则前先 diagnose

- `diagnose <text>` 在改过滤规则前先看命中情况；`context doctor` 检查 profile/context 是否缺 major signal 或过期。
- 诊断类命令**只读**（不更新命中计数、不改索引）。
- `trigger check` 只读、`trigger hit` 才写——**读写分离**是这套工具的一致设计原则。
