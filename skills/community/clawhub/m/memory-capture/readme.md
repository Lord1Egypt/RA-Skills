# memory-capture · 原理、部署与移植指南

> 把每天的会话**自动沉淀到带日期的每日笔记**。原始 turn 先落到中间 inbox（turns.jsonl），再经采集/审核/渲染三段式晋升为笔记；不改写 `MEMORY.md`，仅检测其容量并提醒用户自行摘要。
> 本文面向两类读者：想搞懂「hook + 记忆加载」原理的人，以及要把本技能移植到别的机器 / 打包上 clawhub 的人。
> 所有结论均对照 PicoClaw 源码核实（版本 `bbf6893`），关键处标注了文件与行号，便于自行复核。

---

## 0. 一句话概览

- **捕获端**：一个 observe 型 **process hook**，每轮对话结束时把 `user + final` 追加到 `memory/inbox/turns.jsonl`。**不调用大模型**。
- **提炼端**：每天一个 **cron agent_turn**，先跑确定性脚本采集候选，再由**大模型语义审核**写 `decisions.json`，最后脚本渲染成 `memory/YYYYMM/YYYYMMDD.md`。**只有这一步调用大模型**。
- **守护端**：同一 cron 末尾（或独立 cron）检查 `MEMORY.md` 体积，超 20KB 提醒用户摘要——**只提醒，不自动摘要**。

设计铁律：**MEMORY.md 是全量注入 system prompt 的热记忆，必须精简；每日笔记才是沉淀池。**

---

## 1. 原理一：process hook 是怎么工作的

### 1.1 传输协议

PicoClaw 的 process hook 是一个**独立子进程**，网关用 **stdio JSON-RPC 2.0** 跟它通信：每行一个 JSON 消息（协议定义见源码 `docs/architecture/hooks/hook-json-protocol.zh.md`）。

握手（`hook.hello`）——网关启动 hook 进程后先发，hook 必须回 `ok:true`，否则进程被终止：

```json
→ {"jsonrpc":"2.0","id":1,"method":"hook.hello","params":{"name":"...","modes":["observe",...]}}
← {"jsonrpc":"2.0","id":1,"result":{"ok":true}}
```

事件通知（`hook.runtime_event`）——观察型事件**只广播、无需响应**（`id` 为 0 或不存在）：

```json
{"jsonrpc":"2.0","method":"hook.runtime_event","params":{
  "kind":"agent.turn.end",
  "scope":{"channel":"weixin","chat_id":"...","session_key":"...","turn_id":"..."},
  "payload":{"UserMessage":"...","FinalContent":"...","Status":"...","Iterations":3}
}}
```

### 1.2 为什么用 observe 而不用拦截型 hook

hook 分两类：

- **拦截型**（`before_llm` / `before_tool` / `after_llm` / `after_tool`）：能 `modify`/`abort_turn`，**在关键路径上**，一个 bug 会拖垮所有会话。
- **观察型**（observe）：只读、非阻塞、失败隔离。本技能只挂 `observe: ["turn_end"]`（旧名，源码会归一化为 `agent.turn.end`，见协议文档 477 行），即便 hook 崩溃也不影响主对话。

`capture_hook.py` 因此遵守三条纪律：
1. `runtime_event` 不回包（notification 语义）；
2. 所有异常吞掉写 stderr，绝不往 stdout 写非 JSON-RPC 内容（stdout 是协议通道）；
3. 只追加到中间 inbox，**不摘要、不分类、不改写 MEMORY.md**；MEMORY.md 仅由守护脚本检测容量、超限提醒用户自行摘要。

> 这就是「捕获端零大模型调用」的由来：它 import 的只有 `json/os/sys/time/datetime`，纯文件 I/O。

### 1.3 hook 是怎么被拉起和配置的

配置结构见源码 `pkg/config/config.go:212-245`：

```go
type HooksConfig struct {
    Enabled   bool
    Processes map[string]ProcessHookConfig
}
type ProcessHookConfig struct {
    Enabled   bool
    Transport string            // "stdio"
    Command   []string          // 拉起进程的 argv
    Dir       string            // 工作目录
    Env       map[string]string // 注入环境变量（移植关键！）
    Observe   []string          // ["turn_end"]
    Intercept []string
}
```

网关按 `Command` 拉起子进程，握手后把匹配的 observe 事件推给它。**改配置后需 `POST /reload`**（热重载，PID 不变、会话不断），如何安全 reload 见 `picoclaw-config-reload` 技能。

**验证 hook 是否真的活了**：`ps` 里能看到 `capture_hook.py` 进程（父进程是网关）就是最硬证据；再发一条真实消息，看 `turns.jsonl` 是否新增行。

---

## 2. 原理二：记忆是怎么加载进 prompt 的

这是「为什么写每日笔记而不是堆 MEMORY.md」的根基，源码路径：

- `pkg/agent/memory.go`
  - `GetMemoryContext()`（134 行）= 长期记忆 `MEMORY.md` + `GetRecentDailyNotes(3)`。
  - `GetRecentDailyNotes(days)`（108 行）取 **today / today-1 / today-2** 三个自然日的 `memory/YYYYMM/YYYYMMDD.md`，用 `---` 拼接。
- `pkg/agent/context.go:309-317`：把上面的结果包成 `PromptPart`（`ID=context.memory`，前缀 `# Memory`），内分 `## Long-term Memory` 与 `## Recent Daily Notes`，**直接进 system prompt**。

含义：

1. **MEMORY.md 每轮全量注入** → 必须保持精简（本技能设 20KB 守护阈值）。
2. **每日笔记在写入后 3 天内每轮自动可见**，第 4 天起退出窗口（文件仍在磁盘，要用才需主动读）。
3. 本技能 cron 在 **04:50** 跑，写的是**前一天**的笔记（`target_date()` = 昨天）——写入当日正好落进 `today-1` 窗口，立刻生效。
4. mtime 缓存（`context.go` 的 invalidation 逻辑）会在笔记文件变动后重建 system prompt，**无需 reload**。

> 结论：脚本只负责「按正确日期把文件写到正确位置」，注入是 PicoClaw 原生机制，两者解耦。

---

## 2.5 本机实测事实（路径 / 目录 / hook 协议）

> 以下是本机（工作区 `/vol3/1000/workspace`）实测确认的关键事实，原先是 SKILL.md 的「关键事实」小节，2026-12-14 迁至此处，SKILL.md 只留指针。

| 项 | 值 |
|---|---|
| 工作区 | `/vol3/1000/workspace` |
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

---

## 3. 原理三：完整数据流与 token 成本

```
每轮对话结束 agent.turn.end
   │  process hook observe（全频道）
   ▼
memory/inbox/turns.jsonl                     ← 原始 turn，只追加        【0 LLM】
   │
   │  04:50 cron（一个 agent_turn 走完三步）
   ▼
① refine_daily.py collect
     ├ 原始证据归档 evidence/raw-YYYYMMDD.json（先存证据）
     └ 规则挡寒暄 + 跨源去重 → candidates.json（正文不截断、不分类）  【0 LLM】
   │
② agent 读 reference/review-rules.md + candidates.json，逐条语义审核
     → decisions.json（过滤/合并/分级 S1-S4/摘要，每条带证据锚点）   【★唯一 LLM】
   │
③ refine_daily.py apply
     → 校验锚点 → 渲染 memory/YYYYMM/YYYYMMDD.md（追加、幂等）       【0 LLM】
   │
   └→ guard_memory_size.py --json（超 20KB 则 agent 推送摘要提醒）   【0 LLM】
```

**token 成本几乎全在 04:50 那一步的语义审核**；hook 每轮都跑、collect 每天跑，都是纯标准库脚本，不花 token。`collect` 里那句注释「硬编码垃圾前置过滤（省 agent 的 token）」正是这个设计意图——脚本先挡掉一眼无价值的寒暄，把有限的上下文留给模型做真正的判断。

---

## 4. 安装与配置（通用步骤）

### 4.1 前置

- PicoClaw（含 process hook 支持，版本≥ `bbf6893`）。
- `python3`（仅需标准库，无 pip/npm 依赖；clawhub 安装器声明 `requires.bins: ["python3"]` 即可）。
- 已知**工作区绝对路径**（下文记为 `<WS>`，例如 `/vol3/1000/workspace`）。脚本默认按本机路径写死，移植必须覆盖，见第 5 节。

### 4.2 配置 hook（关键）

在 **gateway 实际读取的 config.json**（由网关进程环境变量 `PICOCLAW_CONFIG` 指定；本机是 `/vol3/@apphome/picoclaw/.picoclaw/config.json`，**不是** appdata 那份）的 `hooks` 节点写入：

```jsonc
{
  "hooks": {
    "enabled": true,
    "processes": {
      "capture_memory": {
        "enabled": true,
        "transport": "stdio",
        "command": ["python3", "<WS>/skills/memory-capture/scripts/capture_hook.py"],
        "observe": ["turn_end"],
        "env": {
          "MEMORY_CAPTURE_INBOX": "<WS>/memory/inbox/turns.jsonl",
          "MEMORY_CAPTURE_CHANNELS": ""
        }
      }
    }
  }
}
```

- `env.MEMORY_CAPTURE_INBOX` 可省略——脚本已能按 `command` 路径自推断 `<WS>`；但显式写绝对路径更稳（避免 gateway 拉起进程时 cwd 不确定的历史问题）。
- `MEMORY_CAPTURE_CHANNELS` 留空 = 全频道；填 `"weixin,qq,wecom,dingtalk,feishu"` 则只收这些频道。任意 PicoClaw 频道名都可用，不限于 QQ。
- 改完 **必须 reload**：`POST /reload`（本机可用 `picoclaw-config-reload` 技能的脚本；别的用户直接调网关 reload 接口或按官方方式操作）。**不要 kill 重启**。

> ⚠️ 本机专属提示：`picoclaw-config-reload/scripts/picoclaw_reload.py set <path> <json>` 是这台机器的便利工具，别的用户没有。上表 config 片段才是通用写法。

### 4.3 配置 cron（关键）

用 PicoClaw 内建 cron 工具建一个 `agent_turn` 任务（**每天 04:50**）：

**message 模板**（把 `<WS>` 替换为实际路径）：

```
现在是每日记忆整理时间。严格按三步执行，不要跳步：

1) 运行 `python3 <WS>/skills/memory-capture/scripts/refine_daily.py collect` 得到 candidates.json。
2) 先读 `<WS>/skills/memory-capture/reference/review-rules.md`，再读 `<WS>/memory/inbox/candidates.json`，
   逐条语义审核，按其中 instruction + 规则写 `<WS>/memory/inbox/decisions.json`
   （过滤寒暄/状态、合并同主题、分级 S1-S4、精炼摘要；每条 keep 的 summary 必须能在
   evidence 文件里找到依据，禁止编造）。若 candidate_count=0，跳过第 2、3 步。
3) 运行 `python3 <WS>/skills/memory-capture/scripts/refine_daily.py apply` 落盘笔记。
4) 最后运行 `python3 <WS>/skills/memory-capture/scripts/guard_memory_size.py --json`；
   若 need_summary=true，推送一条提醒用户摘要 MEMORY.md，否则静默。

只做上述动作，回复一句简短执行报告即可。报告由当前 cron 会话的频道投递（微信 / 企业微信 / 钉钉 / 飞书 / QQ / Telegram 等均可）；**不要写死任何 `channel` / `chat_id` / `chat_type`，也不要限定为 QQ**。若使用消息工具，使用当前会话自带的 channel/to，不要手动指定平台。
```

要点：
- **cron 的 `channel/to` 自动取建任务时所在会话**，在哪个频道建就投递到哪个频道（源码 `cron.go:166-167`）。按此机制选择你希望收到报告的频道即可（微信、企业微信、钉钉、飞书、QQ、Telegram 等均可），**不要限定仅 QQ**。
- cron 任务按 channel 隔离：`cron list/get` 只看当前会话的任务，跨频道看不到 ≠ 丢失。同一份提炼任务只需在**一个**频道建；如果想让多个频道都收到报告，就在各频道分别建任务，但每天会产生多份 LLM 提炼，注意成本。
- 手改磁盘 `cron/jobs.json` **不生效且会被内存覆盖**；要用 cron 工具的 `get`/`update` 改。
- 容量守护可合并进本任务（推荐，省一个 cron），也可单独建 23:55 的任务。

> ⚠️ 关于 iLink 类频道 context_token：若把 cron 建在会 24h 过期 context_token 的频道，静默过久 token 会过期导致推送失败。这是平台机制问题，换用支持长期 token 的频道即可，与本技能无关。

### 4.4 验证

```sh
# 1) hook 进程活着
ps aux | grep capture_hook

# 2) 发一条真实消息后，inbox 应新增
tail -n 3 <WS>/memory/inbox/turns.jsonl

# 3) 手动跑采集（不落盘到笔记，只生成候选）
python3 <WS>/skills/memory-capture/scripts/refine_daily.py collect --json

# 4) 预览渲染
python3 <WS>/skills/memory-capture/scripts/refine_daily.py apply --dry-run

# 5) 容量
python3 <WS>/skills/memory-capture/scripts/guard_memory_size.py --json
```

---

## 5. 路径硬编码问题与移植（上 clawhub 必读）

这是移植最容易踩的坑。**当前版本已完成零硬编码改造**：三个脚本都从 `__file__` 自推断工作区，不再写死本机路径；env 仍可覆盖以适配非标准布局。下表记录改造点（供二次开发理解）：

| 位置 | 改造前硬编码默认值 | 改造后（当前版本） | env 覆盖 |
|---|---|---|---|
| `capture_hook.py` | `INBOX = /vol3/.../turns.jsonl` | `__file__` 上溯得 `<WS>` + `memory/inbox/turns.jsonl` | `MEMORY_CAPTURE_INBOX` |
| `guard_memory_size.py` | `DEFAULT_MEM = /vol3/.../MEMORY.md` | `__file__` 上溯 4 级得 `<WS>` + `memory/MEMORY.md` | `MEMORY_CAPTURE_MEM` / `--path` |
| `guard_memory_size.py` | `DEFAULT_LIMIT = 20480` | 同左（未变） | `MEMORY_CAPTURE_LIMIT` / `--limit` |
| `refine_daily.py` | `WS = /vol3/1000/workspace` | `__file__` 上溯得 `<WS>` | `MEMORY_CAPTURE_WORKSPACE` |
| hook `command` | 配置里写死脚本绝对路径 | — | 安装时替换 `<WS>`（见 4.2） |
| 4.3 的 cron message | 写死 `<WS>` 多处 | — | 安装时替换 `<WS>` |

两级推断逻辑（脚本位于 `<WS>/skills/memory-capture/scripts/`）：

```python
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../skills/memory-capture
WS = os.path.dirname(os.path.dirname(SKILL_DIR))                          # <WS>
```

> hook 的 `command` 和 cron message 里的 `<WS>` 仍需安装时替换——这两处在配置/文案里，不是脚本能自推断的。若嫌替换麻烦，可把技能固定装在 `<WS>/skills/memory-capture`（标准位置），再用安装脚本做一次字符串替换即可。

### 5.2 其它平台差异

- **时区**：脚本内 `CST = timezone(timedelta(hours=8))` 写死 UTC+8。非东八区用户需改（或加 `MEMORY_CAPTURE_TZ` env）。每日笔记按自然日归属，时区错了会串日期。
- **sessions 结构**：`collect` 依赖 `sessions/*.jsonl`（每行 `{role, content, created_at}`）+ 同名 `.meta.json` 的 `scope.channel`。这是 PicoClaw 原生格式，但别的 agent（OpenClaw/Claude 等）结构不同，不能直接复用。
- **记忆目录约定**：`memory/MEMORY.md`、`memory/YYYYMM/YYYYMMDD.md` 是 PicoClaw 原生约定（`memory.go` 写死），换平台需改渲染路径。
- **context_token**：若把 cron 建在 iLink 类频道，静默过久 token 会过期导致推送失败（腾讯 iLink 机制，与本项目无关）。选直连频道更稳。

---

## 6. 可配置项速查（env）

| 变量 | 默认 | 作用 |
|---|---|---|
| `MEMORY_CAPTURE_WORKSPACE` | 自推断（`<WS>`） | 工作区根，sessions/memory 都基于它 |
| `MEMORY_CAPTURE_INBOX` | `<WS>/memory/inbox/turns.jsonl` | turn inbox 路径 |
| `MEMORY_CAPTURE_CHANNELS` | 空（全频道） | 频道白名单，逗号分隔 |
| `MEMORY_CAPTURE_LOOKBACK_DAYS` | `3` | 提炼回溯天数 |
| `MEMORY_CAPTURE_TARGET_DATE` | 空（取昨天） | 手动补跑/验证时指定目标日 `YYYY-MM-DD` |
| `MEMORY_CAPTURE_MAX_BYTES` | `5MB` | inbox 轮转阈值 |
| `MEMORY_CAPTURE_MEM` | `<WS>/memory/MEMORY.md` | 容量检测目标文件 |
| `MEMORY_CAPTURE_LIMIT` | `20480` | 容量阈值（字节） |

---

## 7. 漏跑补录

04:50 cron 若跳过：跳 1 天不用管（collect 窗口 = `[目标日-2, 目标日]` 共 3 天，靠时间戳 + `.daily_seen` 去重，后续能补）。**连续跳过 ≥2 天**会永久漏记（X 日的对话只落在 X+1/X+2/X+3 三次 collect 窗口，X 当天 04:50 不含 X），需手动补：

```sh
# 逐天补，从最早漏掉那天开始；collect 与 apply 必须用同一个 TARGET_DATE
MEMORY_CAPTURE_WORKSPACE=<WS> MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 <WS>/skills/memory-capture/scripts/refine_daily.py collect
# 读 reference/review-rules.md + candidates.json → 写 decisions.json（同三步）
MEMORY_CAPTURE_WORKSPACE=<WS> MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 <WS>/skills/memory-capture/scripts/refine_daily.py apply
```

apply 会校验候选包 `date` == 目标日，不一致 rc=2 拒绝（防跨天串数据）。笔记是追加 + `.daily_seen` 幂等，重复补同一天不会重复写入。

---

## 8. 已知限制 / 设计取舍

- **不自动摘要 MEMORY.md**：只检测 + 提醒。摘要是人工/独立流程的事，避免自动摘要误伤热记忆。
- **判断权在 agent 不在脚本**：脚本只做确定性采集 + 锚点校验，绝不关键词归纳；语义判断必须由大模型完成，所以三步里的第 ② 步不能省。
- **inbox 无统一清理 cron**：`turns.jsonl` 只追加，超 5MB 改名备份（备份不自动删）。`candidates.json`/`decisions.json` 在 collect 时被覆盖。
- **每日笔记无独立体积守护**：只有 MEMORY.md 有；同日多次 apply 靠 `.daily_seen` 幂等挡重复。
- **摘要软性精简（非硬约束）**：审核 agent 要把每条摘要压到能独立看懂的最少字数（保留结论/数字/路径/命令/约束，删过程与铺垫，长报告浓缩成一条），但**不按 S1/S2 等级区别对待、不硬性要求高分级留全文**，准确性优先于篇幅。规则见 `reference/review-rules.md`「摘要精简」节，同时写进了 collect 的 `instruction`。2026-11-29 落地。
- **hook 只写 stdout 的 JSON-RPC 响应**：日志走 stderr，否则污染协议通道。

---

## 9. 发布到 ClawHub

本技能发布在 ClawHub（技能目录，文件夹含 `SKILL.md`）。发布流程：

1. 安装 CLI：`npm i -g clawhub`（或 `pnpm add -g clawhub`）。
2. 登录：`clawhub login`（按提示 GitHub 授权；无头环境用 `clawhub login --token clh_...`）。
3. 先 dry-run：`clawhub skill publish ./memory-capture --dry-run`。
4. 正式发布：`clawhub skill publish ./memory-capture --version <当前版本> --changelog "本次变更说明"`。
   - 版本号以 frontmatter `version` 为准；变更递增 patch，也可用 `--version` 显式指定。
   - 可加 `--categories other --topics memory,picoclaw`（topic 名以控制台可用值为准）。
5. 验证：`clawhub inspect @<你的句柄>/memory-capture`，在 https://clawhub.ai 搜索 `picoclaw memory` 应能命中（description 已含关键词）。

打包：ClawHub CLI 直接读取技能文件夹，无需手动打包。若自行分发，确保 `.bak*` / `__pycache__` 备份文件不进入发布目录（可用 `.clawhubignore` 排除）。

---

## 附：目录结构

```
memory-capture/
├─ SKILL.md            # 技能说明（触发词、设计原则、数据流、脚本、部署、日常使用）
├─ readme.md           # 本文档：原理 + 本机实测事实(2.5) + 部署 + 移植
├─ reference/
│  ├─ review-rules.md             # 精简审核规则（供 04:50 审核 agent 读，约 3.9KB）
│  ├─ memory-sync-borrowings.md   # 已删 agent-memory-sync 技能的设计思想存档
│  └─ session-archive.md          # 旧会话批量归档方案全文（数据流/字段映射/踩坑/校验）
├─ .clawhubignore      # 发布时排除 *.bak / __pycache__ 等
└─ scripts/
   ├─ capture_hook.py               # process hook：turn_end → inbox（0 LLM）
   ├─ refine_daily.py               # collect / apply / status（0 LLM）
   ├─ guard_memory_size.py          # 容量检测（0 LLM）
   ├─ archive_picoclaw_sessions.py  # 旧会话批量归档编排器（--all/--keys/--clean/--dry-run/--verify）
   ├─ mv_archive_export.py          # 归档引擎（openclaw-only，输出 v3.1 兼容）
   ├─ picoclaw_to_mindvault.py      # PicoClaw jsonl → mindvault 格式转换
   └─ mv_jsonl_to_md.py             # jsonl 归档 → Markdown 阅读器
```
