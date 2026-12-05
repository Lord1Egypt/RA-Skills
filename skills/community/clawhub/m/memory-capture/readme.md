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
② agent 读 review-rules.md + candidates.json，逐条语义审核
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
- 已知**工作区绝对路径**（下文记为 `<WS>`）和 agent 实际加载的 memory 目录（即 `<WS>/memory`）。安装时由 agent 一次性写入 env，脚本不推断、不修正；见第 5 节。

### 4.2 配置 hook（关键）

在 **gateway 实际读取的 config.json**（由网关进程环境变量 `PICOCLAW_CONFIG` 指定；本机是 `/vol1/@apphome/picoclaw/.picoclaw/config.json`，**不是** appdata 那份）的 `hooks` 节点写入：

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
          "MEMORY_CAPTURE_WORKSPACE": "<WS>",
          "MEMORY_CAPTURE_MEMORY_DIR": "<WS>/memory",
          "MEMORY_CAPTURE_CHANNELS": ""
        }
      }
    }
  }
}
```

- `env.MEMORY_CAPTURE_WORKSPACE` / `env.MEMORY_CAPTURE_MEMORY_DIR` **必填**：安装时由 agent 一次性写入绝对路径。两者必须配套（后者等于 `<WS>/memory`）。脚本不按 `__file__` 推断、不给默认值兜底：缺失、相对路径、或与 agent 实际加载目录不一致，直接失败并提示。**安装配置给什么 memory 路径就是什么路径，agent 不会自行修正**。每日笔记只有落在 agent 原生加载的 memory 目录里才会被注入 system prompt，否则收集的记忆没有意义。
- 触发提炼的 cron 任务同样依赖这两个 env（在任务脚本调用处导出）；所有路径由 `<MEMORY_DIR>` + 固定相对片段拼出。
- `MEMORY_CAPTURE_CHANNELS` 留空 = 全频道；填 `"weixin,qq,wecom,dingtalk,feishu"` 则只收这些频道。任意 PicoClaw 频道名都可用，不限于 QQ。
- 改完 **必须 reload**：`POST /reload`（本机可用 `picoclaw-config-reload` 技能的脚本；别的用户直接调网关 reload 接口或按官方方式操作）。**不要 kill 重启**。

> ⚠️ 本机专属提示：`picoclaw-config-reload/scripts/picoclaw_reload.py set <path> <json>` 是这台机器的便利工具，别的用户没有。上表 config 片段才是通用写法。

### 4.3 配置 cron（关键）

用 PicoClaw 内建 cron 工具建一个 `agent_turn` 任务（**每天 04:50**）：

**message 模板**（把 `<WS>` 替换为实际路径）：

```
现在是每日记忆整理时间。严格按三步执行，不要跳步：

1) 运行 `python3 <WS>/skills/memory-capture/scripts/refine_daily.py collect` 得到 candidates.json。
2) 先读 `<WS>/skills/memory-capture/review-rules.md`，再读 `<WS>/memory/inbox/candidates.json`，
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

## 5. 路径契约与移植（上 clawhub 必读）

**当前版本零推断**：三个脚本都从 env 一次性读取路径，不再按 `__file__` 推断工作区，也不写默认值兜底。安装时由 agent 配置一次，之后路径错了就是错了——脚本直接失败并提示，绝不"修正"。

| 变量 | 必填 | 作用 |
|---|---|---|
| `MEMORY_CAPTURE_WORKSPACE` | 是 | 工作区根绝对路径，sessions 基于它 |
| `MEMORY_CAPTURE_MEMORY_DIR` | 是 | agent 实际加载的 memory 目录绝对路径，必须等于 `<WORKSPACE>/memory` |

从这两个根派生（固定相对片段，不可由运行时覆盖）：

| 派生路径 | 由谁派生 |
|---|---|
| `<WS>/sessions/*.jsonl` | `WORKSPACE` + `sessions` |
| `<MEMORY_DIR>/inbox/turns.jsonl` | `MEMORY_DIR` + `inbox/turns.jsonl` |
| `<MEMORY_DIR>/inbox/{evidence,candidates.json,decisions.json,.daily_seen}` | `MEMORY_DIR` + `inbox/...` |
| `<MEMORY_DIR>/YYYYMM/YYYYMMDD.md`（每日笔记） | `MEMORY_DIR` + 日期 |
| `<MEMORY_DIR>/MEMORY.md`（容量检测目标） | `MEMORY_DIR` + `MEMORY.md` |

**失败策略（不静默修正）**：env 缺失、非绝对路径、或 `MEMORY_DIR != <WORKSPACE>/memory` → stderr 打印明确原因 + 非 0 退出。之所以强制后者，是因为 PicoClaw 原生只把 `<WS>/memory/MEMORY.md` 和最近 3 天 `<WS>/memory/YYYYMM/YYYYMMDD.md` 注入 system prompt；写到别处 agent 不会自动加载，记忆收集就白费了。安装配置给出的 memory 路径就是脚本使用的路径。

**写入安全边界**：所有可写目标都在 `<MEMORY_DIR>` 内，越界直接失败；脚本不提供任何路径改写/回退逻辑。hook 的 `command` 与 cron message 里的 `<WS>` 仍由安装时 agent 替换一次，之后不再变动。

### 5.2 其它平台差异

- **时区**：脚本内 `CST = timezone(timedelta(hours=8))` 写死 UTC+8。非东八区用户需改（或加 `MEMORY_CAPTURE_TZ` env）。每日笔记按自然日归属，时区错了会串日期。
- **sessions 结构**：`collect` 依赖 `sessions/*.jsonl`（每行 `{role, content, created_at}`）+ 同名 `.meta.json` 的 `scope.channel`。这是 PicoClaw 原生格式，但别的 agent（OpenClaw/Claude 等）结构不同，不能直接复用。
- **记忆目录约定**：`memory/MEMORY.md`、`memory/YYYYMM/YYYYMMDD.md` 是 PicoClaw 原生约定（`memory.go` 写死），换平台需改渲染路径。
- **context_token**：若把 cron 建在 iLink 类频道，静默过久 token 会过期导致推送失败（腾讯 iLink 机制，与本项目无关）。选直连频道更稳。

---

## 6. 环境变量速查（安装时由 agent 一次性配置）

| 变量 | 必填 | 作用 |
|---|---|---|
| `MEMORY_CAPTURE_WORKSPACE` | 是 | 工作区根绝对路径，sessions/memory 都基于它；不推断、不修正 |
| `MEMORY_CAPTURE_MEMORY_DIR` | 是 | agent 实际加载的 memory 目录绝对路径，必须 `<WORKSPACE>/memory`；每日笔记写这里 |
| `MEMORY_CAPTURE_CHANNELS` | 否 | 频道白名单，逗号分隔，留空=全频道 |
| `MEMORY_CAPTURE_LOOKBACK_DAYS` | 否 | 提炼回溯天数，默认 3 |
| `MEMORY_CAPTURE_TARGET_DATE` | 否 | 手动补跑/验证时指定目标日 `YYYY-MM-DD` |
| `MEMORY_CAPTURE_MAX_BYTES` | 否 | inbox 轮转阈值，默认 5MB |
| `MEMORY_CAPTURE_LIMIT` | 否 | 容量阈值（字节），默认 20480 |

> 不再有 `MEMORY_CAPTURE_INBOX` / `MEMORY_CAPTURE_MEM` 这类路径覆盖变量——所有路径从上面两个必填根派生；越界或不一致直接失败，脚本不修正。

---

## 7. 漏跑补录

04:50 cron 若跳过：跳 1 天不用管（collect 窗口 = 目标日 + 前 2 天共 3 天，靠时间戳 + `.daily_seen` 去重，次日能补）。**连续跳过 ≥3 天**会永久漏记，需手动补：

```sh
# 逐天补，从最早漏掉那天开始；collect 与 apply 必须用同一个 TARGET_DATE
MEMORY_CAPTURE_WORKSPACE=<WS> MEMORY_CAPTURE_MEMORY_DIR=<WS>/memory MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 <WS>/skills/memory-capture/scripts/refine_daily.py collect
# 读 review-rules.md + candidates.json → 写 decisions.json（同三步）
MEMORY_CAPTURE_WORKSPACE=<WS> MEMORY_CAPTURE_MEMORY_DIR=<WS>/memory MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD python3 <WS>/skills/memory-capture/scripts/refine_daily.py apply
```

apply 会校验候选包 `date` == 目标日，不一致 rc=2 拒绝（防跨天串数据）。笔记是追加 + `.daily_seen` 幂等，重复补同一天不会重复写入。

---

## 8. 已知限制 / 设计取舍

- **不自动摘要 MEMORY.md**：只检测 + 提醒。摘要是人工/独立流程的事，避免自动摘要误伤热记忆。
- **判断权在 agent 不在脚本**：脚本只做确定性采集 + 锚点校验，绝不关键词归纳；语义判断必须由大模型完成，所以三步里的第 ② 步不能省。
- **inbox 无统一清理 cron**：`turns.jsonl` 只追加，超 5MB 改名备份（备份不自动删）。`candidates.json`/`decisions.json` 在 collect 时被覆盖。
- **每日笔记无独立体积守护**：只有 MEMORY.md 有；同日多次 apply 靠 `.daily_seen` 幂等挡重复。
- **摘要软性精简（非硬约束）**：审核 agent 要把每条摘要压到能独立看懂的最少字数（保留结论/数字/路径/命令/约束，删过程与铺垫，长报告浓缩成一条），但**不按 S1/S2 等级区别对待、不硬性要求高分级留全文**，准确性优先于篇幅。规则见 `review-rules.md`「摘要精简」节，同时写进了 collect 的 `instruction`。2026-11-29 落地。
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
├─ SKILL.md            # 技能说明（触发词、数据流、关键事实、部署步骤）
├─ readme.md           # 本文档：原理 + 部署 + 移植
├─ review-rules.md     # 精简审核规则（供 04:50 审核 agent 读，约 3.9KB）
└─ scripts/
   ├─ capture_hook.py       # process hook：turn_end → inbox（0 LLM）
   ├─ refine_daily.py       # collect / apply / status（0 LLM）
   └─ guard_memory_size.py  # 容量检测（0 LLM）
```
