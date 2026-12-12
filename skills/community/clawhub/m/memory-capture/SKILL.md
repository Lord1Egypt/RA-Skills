---
name: memory-capture
version: 1.1.7
description: 'PicoClaw memory 会话记忆技能：读取 hook 的 turn_end 通告，先把会话追加到中间 inbox（turns.jsonl），再由 collect/decisions/apply 三段式沉淀成带日期的每日笔记；不改写 MEMORY.md，仅检测其容量、超限时提醒用户自行摘要。触发：捕获记忆、写每日笔记、记忆捕获、memory capture、会话归档、picoclaw memory、agent memory。'
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
permissions:
  - env
  - file_read
  - file_write
metadata:
  openclaw:
    emoji: "🧠"
    requires:
      bins: ["python3"]
    envVars:
      - name: MEMORY_CAPTURE_CHANNELS
        required: false
        description: '可选的频道白名单（逗号分隔）。留空=全频道，支持 qq/weixin/wecom/dingtalk/feishu/telegram 等任意 PicoClaw 频道。'
      - name: MEMORY_CAPTURE_INBOX
        required: false
        description: 'turn inbox 路径，默认从技能目录推断 <WS>/memory/inbox/turns.jsonl。'
      - name: MEMORY_CAPTURE_WORKSPACE
        required: false
        description: '工作区根目录，默认从技能目录推断。'
      - name: MEMORY_CAPTURE_MEM
        required: false
        description: '热记忆容量检测目标文件，默认 <WS>/memory/MEMORY.md。'
      - name: MEMORY_CAPTURE_LIMIT
        required: false
        description: 'MEMORY.md 容量阈值（字节），默认 20480。'
      - name: MEMORY_CAPTURE_LOOKBACK_DAYS
        required: false
        description: '提炼回溯天数，默认 3。'
      - name: MEMORY_CAPTURE_TARGET_DATE
        required: false
        description: '手动补跑时指定目标日期 YYYY-MM-DD。'
      - name: MEMORY_CAPTURE_MAX_BYTES
        required: false
        description: 'inbox 轮转阈值（字节），默认 5MB。'
---

# memory-capture · 会话记忆捕获

> 上架 clawhub 用的描述：PicoClaw memory 会话记忆技能。读取 hook 的 turn_end 通告先追加到中间 inbox（turns.jsonl），再经 collect/decisions/apply 三段式把 QQ / 微信 / 企业微信 / 钉钉 / 飞书等任意频道的会话沉淀成带日期的每日笔记；不改写 MEMORY.md，仅检测其容量、超限时提醒用户自行摘要。

把每天的会话自动沉淀到**带日期的每日笔记**，而不是往 `MEMORY.md` 里堆（那样很快爆 token）。原始 turn 先落在**中间 inbox**，提炼时再读取、审核、晋升为笔记。

## 设计原则（三条，对应需求）
1. **改写每日笔记，不改写 MEMORY.md**——`MEMORY.md` 是全量注入 system prompt 的热记忆，必须保持精简；本技能对它**只检测容量、超限提醒用户自行摘要**，不自动摘要、不改写内容。
2. **写之前先检索前 3 天会话**——把近 3 天 sessions + hook inbox 一起看，去重合并后再写今天，避免孤立片段。
3. **MEMORY.md 容量守护交给 cron**——每日检测体积，>20KB 推送提醒摘要；捕获技能本身不做摘要。

> 审核规则摘自 agent-memory-sync 并精简为 `reference/review-rules.md`（约 4.9KB）：先存原始证据、再由 agent 语义审核晋升；合并同主题、分级（S1-S4）、摘要软性精简（不硬留全文）、保留证据锚点不许编造。

## 组成与数据流（2026-11-29 方案 B：判断权交给大模型）

```
每轮对话结束 (agent.turn.end)
   │  process hook observe（全局，全频道）
   ▼
memory/inbox/turns.jsonl        ← 原始 turn（user + final + scope），只追加
   │
   │  04:50 cron：agent 分三步（不再用关键词启发式归纳）
   ▼
① python3 refine_daily.py collect
     → 原始证据原样归档 evidence/raw-YYYYMMDD.json（先存证据）
     → 规则挡掉明显寒暄 + 跨来源去重 → candidates.json（正文不截断）
   │
② agent 读 candidates.json 逐条语义审核
     → 过滤寒暄/状态、合并同主题、分级归类、精炼摘要
     → 写 decisions.json（每条须有证据锚点，禁止编造）
   │
③ python3 refine_daily.py apply
     → 校验锚点 → 渲染今日笔记 → memory/YYYYMM/YYYYMMDD.md（追加，幂等）

另：23:55 cron → guard_memory_size.py → 超 20KB 则 agent 推送摘要提醒
```

## 关键事实（本机实测）
| 项 | 值 |
|---|---|
| 工作区 | `/vol3/1000/picoclaw` |
| 会话记录 | `sessions/*.jsonl`（`{role, content, created_at}`）+ 同名 `.meta.json`（`scope.channel`） |
| hook inbox | `memory/inbox/turns.jsonl` |
| 每日笔记 | `memory/YYYYMM/YYYYMMDD.md`（PicoClaw 原生会注入最近 3 天） |
| 热记忆 | `memory/MEMORY.md`（每轮全量注入，务必精简） |
| hook 协议 | stdio JSON-RPC 2.0；`hook.runtime_event` 是 notification（无 id、无需响应），事件名 `agent.turn.end`，payload PascalCase `UserMessage`/`FinalContent` |
| hook 配置 | gateway config.json 的 `hooks.enabled` + `hooks.processes.capture_memory.*` |
| 生效方式 | 改配置后 `POST /reload`（见 `picoclaw-config-reload` 技能），**不要重启** |

### 生成的每日笔记 agent 怎么用（源码核实 2026-11-29）

**主动注入，非按需检索**——脚本不用教 agent 去读文件，PicoClaw 原生会把记忆拼进 system prompt：

- `pkg/agent/memory.go:134` `GetMemoryContext()` = 长期记忆 `MEMORY.md` + `GetRecentDailyNotes(3)`（最近 **3 个自然日**的笔记）。
- `pkg/agent/context.go:309-317` 包成 `PromptPart`（`ID=context.memory`, `Title=memory`, 前缀 `# Memory`），内分 `## Long-term Memory` 与 `## Recent Daily Notes` 两块，直接进 system prompt。
- 因此每日笔记在其后 **3 天内每轮自动可见**；第 4 天起退出窗口（文件仍在磁盘，届时要用才需主动读）。
- `GetRecentDailyNotes(3)` 按自然日取 `today / today-1 / today-2` 三个 `YYYYMMDD.md`；本技能 04:50 写的是**前一天**，写入当天即在窗口内。
- mtime 缓存（`context.go:344-379`）会在笔记文件变动后触发 system prompt 重建，新笔记下一轮即生效，无需 reload。
- 这是 PicoClaw 原生机制，与本技能无关——本技能只负责按正确日期把文件写到对的位置。

## 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/capture_hook.py` | process hook：收 turn_end → 追加 inbox。全频道（默认不过滤），可用 env `MEMORY_CAPTURE_CHANNELS` 限定为任意频道，如 `weixin,qq,wecom,dingtalk,feishu`。 |
| `scripts/refine_daily.py` | 三段式：`collect` 采集近 3 天 sessions+inbox→候选包（不截断/不分类）+ 原始证据归档；`apply` 按 agent 写的 decisions.json 校验锚点后渲染今日笔记；`status` 看状态。 |
| `scripts/guard_memory_size.py` | 检测 MEMORY.md 大小，超限输出 `OVER` 信号（不推送）。 |
| `reference/review-rules.md` | 从 agent-memory-sync 摘出的精简审核规则（约 4.9KB）：质量门槛/默认丢弃/合并/reason 枚举/S1-S4 分级/摘要软性精简/decisions.json 格式。4:50 审核 agent 读它作判断标准，免啃 47KB 全文。技能已删，其余设计见 `reference/memory-sync-borrowings.md`。 |

## 部署步骤（一次性）

### 1. 配置 process hook（用已授权的 reload 脚本写 gateway config）
```sh
CFGTOOL=/vol3/1000/picoclaw/skills/picoclaw-config-reload/scripts/picoclaw_reload.py
python3 $CFGTOOL set hooks.enabled true
python3 $CFGTOOL set hooks.processes.capture_memory.enabled true
python3 $CFGTOOL set hooks.processes.capture_memory.transport stdio
python3 $CFGTOOL set 'hooks.processes.capture_memory.command' '["python3","/vol3/1000/picoclaw/skills/memory-capture/scripts/capture_hook.py"]'
python3 $CFGTOOL set 'hooks.processes.capture_memory.observe' '["turn_end"]'
# 重载生效
python3 $CFGTOOL reload
python3 $CFGTOOL verify --since <HH:MM:SS>
```
> `set` 会逐层建路径 + 自动备份 + 原子写。改完**必须 reload**，且用 verify 看日志证据（warn 级别可能吞重载日志，必要时先 `set gateway.log_level info`）。

### 2. 每日 cron（内建 cron 工具，内容不限定频道）
- **提炼**：每天 04:50，agent_turn。agent 依次执行三步：① `python3 .../refine_daily.py collect` → ② 先读 `reference/review-rules.md`，再读 `memory/inbox/candidates.json` 逐条语义审核，按其中 instruction + 规则写 `memory/inbox/decisions.json`（过滤寒暄/合并同主题/分级归类/摘要，每条须有证据锚点、禁止编造）→ ③ `python3 .../refine_daily.py apply` 落盘今日笔记。第 ④ 步运行 `guard_memory_size.py --json`，`need_summary=true` 时在报告里附提醒。**静默分段策略：候选 >15 条时用 spawn 分段并行（避免主 agent 工具迭代超限），但传给子代理的 task 必须限定：调试输出 >> 追加写入 memory/inbox/refine-review.log、结果写 _segN.json、final answer 只能是 "OK"；主 agent 收到回灌后直接合并、不轮询不核对；全程只发 1 条最终报告。**
- **投递频道不限定 QQ**：在哪个频道创建 cron，执行报告就发到哪个频道（微信、钉钉、飞书、QQ、Telegram 等都可以）。cron 的报告是 agent_turn 的产出，按各平台规则发送即可——**不要写死 `channel="qq"` / `chat_id` / `chat_type="direct"`，也不要为 QQ C2C 单独硬编码**。若消息工具要求目标参数，使用当前 cron 会话自带的 `channel/to`，不要手动指定平台。
- **容量守护**：可合并进上面的 04:50 任务（推荐），也可单独建 23:55 的 agent_turn 任务：运行 `python3 .../guard_memory_size.py --json`，若 `need_summary=true` 就推送提醒用户摘要 MEMORY.md；否则静默。

### 3. 验证
- 发一条真实消息 → 检查 `memory/inbox/turns.jsonl` 是否新增记录（触发 hook）。
- 手动跑一次完整三步（`collect` → 读 `reference/review-rules.md` 审核写 `decisions.json` → `apply --dry-run`）看今日笔记预览；若尚未写 `decisions.json`，可先 `collect --json` 看候选。

## 日常使用
- **手动提炼（完整三步）**：
  1. `python3 scripts/refine_daily.py collect`
  2. 先读 `reference/review-rules.md`，再读 `memory/inbox/candidates.json`，按其中 `instruction` + 规则写 `memory/inbox/decisions.json`
  3. `python3 scripts/refine_daily.py apply`
- **看候选/决策/已写入状态**：`python3 scripts/refine_daily.py status`
- **看候选原文**：`python3 scripts/refine_daily.py collect --json`
- **预览渲染**：`python3 scripts/refine_daily.py apply --dry-run`
- **查容量**：`python3 scripts/guard_memory_size.py --json`

## 漏跑补录（cron 跳过多天时手动补）

04:50 的提炼 cron 若因网关重启等原因跳过，**跳 1 天不用管**：collect 的窗口是「目标日 + 前 2 天」共 3 天（`MEMORY_CAPTURE_LOOKBACK_DAYS=3`，窗口为 `[目标日-2, 目标日]`），靠消息时间戳筛选 + `.daily_seen` 去重，后续跑时仍能覆盖漏掉那天（已写的被 seen 挡住，只补新的）。

**连续跳过 ≥2 天就会永久漏记**：某天 X 只在 X+1/X+2/X+3 三次 collect 的窗口内（X 当天 04:50 整理的是 X-1，不含 X），若这三次全跳过，X 的原始数据虽仍留在 `turns.jsonl`，但再也不会被 collect 选中。此时需手动补录：

```sh
# 逐天补，从最早漏掉的那天开始，TARGET_DATE 填要补的日期
MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 scripts/refine_daily.py collect
# 读 reference/review-rules.md + candidates.json → 写 decisions.json（同三步法）
MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 scripts/refine_daily.py apply --dry-run
MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 scripts/refine_daily.py apply
```

- **collect 与 apply 必须用同一个 `MEMORY_CAPTURE_TARGET_DATE`**：apply 会校验候选包 `date` == 目标日，不一致就 rc=2 拒绝写入（防跨天串数据）。
- 补完一天再补下一天，别跳着来；笔记是追加 + `.daily_seen` 幂等，重复补同一天不会写入重复条目。
- `turns.jsonl` 本身不会被覆盖（只追加；超 5MB 仅改名成 `.时间戳` 备份），所以哪怕拖几天再补，原始材料都还在——前提是没到被轮转备份后仍不补的地步（轮转备份需手动指到 `MEMORY_CAPTURE_INBOX` 才能读）。

## 可配置项（env，写在 hook 的 `env` 或脚本调用处）
| 变量 | 默认 | 说明 |
|---|---|---|
| `MEMORY_CAPTURE_CHANNELS` | 空（全频道） | 逗号分隔的频道白名单，如 `weixin,qq,wecom,dingtalk,feishu` |
| `MEMORY_CAPTURE_INBOX` | `memory/inbox/turns.jsonl` | inbox 路径 |
| `MEMORY_CAPTURE_LOOKBACK_DAYS` | `3` | 提炼时回溯天数 |
| `MEMORY_CAPTURE_LIMIT` | `20480` | MEMORY.md 容量阈值（字节） |

## 注意
- hook 脚本**只写 stdout 的 JSON-RPC 响应**，日志一律走 stderr，否则污染协议通道。
- `runtime_event` 无需响应，脚本对它静默处理，失败也吞掉，绝不影响主对话。
- **中间 inbox 是必要的中转层**：hook 只负责把原始 turn（user + final + scope）追加到 `memory/inbox/turns.jsonl`，不调用大模型、不分类、不写笔记；提炼 cron 再从 inbox（以及近 3 天 sessions）读取、去重、审核后写每日笔记。inbox 原文不会被覆盖（超 5MB 仅改名备份）。
- **判断权在 agent 不在脚本**：collect 只做"挡明显寒暄 + 去重"，正文完整不截断；分类/合并/分级/摘要全由 4:50 的 agent 审核 decisions.json 完成。脚本从不关键词归纳。
- **先存证据再晋升**：原始材料按日归档 `memory/inbox/evidence/raw-YYYYMMDD.json`（按 id 去重、不覆盖），decisions 里每条 summary 必须能在证据里找到依据，apply 会校验锚点，编造的 id 直接丢弃。
- 每日笔记是**追加**不是覆盖；已写入条目的 id 记在 `memory/inbox/.daily_seen`，保证幂等。
- **MEMORY.md 只读检测 + 提醒**：本技能不改写 MEMORY.md 内容；摘要 MEMORY.md 是人工/独立流程的事——本技能只负责写每日笔记 + 检测容量 + 提醒。
