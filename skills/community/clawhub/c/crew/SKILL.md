---
name: crew
description: Split the current iTerm2 pane and start another coding agent (Codex, Antigravity agy or Claude Code, any model and effort) in its own tmux session; members message each other, open a read-only reviewer beside a conversation it suspects of hallucinating (cross-CLI: it reads the other agent's transcript and comments in its own pane), read each CLI's remaining quota and recommend a model per task from quota, a leaderboard snapshot and personal preferences, and save and restore the whole group with its conversations. macOS + iTerm2. Use for /crew ($crew in Codex) or requests like open a codex agent, message design, review this conversation, have opus check for hallucinations, which model for frontend, show quota, save or restore the crew. 在 iTerm2 分屏新开 tmux 里的 agent（codex / agy / claude，可指定模型和 effort），组员互发消息，开只读审阅者检查对话里的幻觉（可跨 CLI 读取原对话），读取三家额度并按任务推荐模型，保存与一键恢复整组。用户运行 /crew，或说新开一个 agent、给 design 发消息、让 astra 审一下这段对话、怀疑有幻觉、做前端用哪个模型、看看额度、保存或恢复 agent 组时使用。
version: 2.1.0
argument-hint: "[spawn [name] [agent] [model] [effort] | send <name> <text> | read <name> | log | review <model> [effort] | advise <task> | quota | rankings | board | task | status | save | restore | doctor]"
allowed-tools:
  - Bash(python3 ~/.claude/skills/crew/scripts/crew.py *)
  - Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/crew.py *)
  - WebFetch(domain:arena.ai)
metadata:
  openclaw:
    emoji: "🧑‍🤝‍🧑"
    homepage: https://github.com/garmanwu/crew
    os: ["macos"]
    requires:
      bins: ["python3", "tmux"]
      anyBins: ["codex", "agy", "claude"]
    envVars:
      - name: CREW_NO_QUOTA
        required: false
        description: 设为 1 时关闭全部额度读取。
      - name: CODEX_HOME
        required: false
        description: Codex 数据目录（默认 ~/.codex），用于读会话 ID 和额度事件。
      - name: CLAUDE_CONFIG_DIR
        required: false
        description: Claude Code 配置目录，用于读 /usage 缓存。
      - name: XDG_CONFIG_HOME
        required: false
        description: 个人配置位置（默认 ~/.config/crew）。
      - name: XDG_CACHE_HOME
        required: false
        description: 额度缓存和探测目录位置（默认 ~/.cache/crew）。
---

# crew

> **English overview.** crew opens another agent CLI (Codex, Antigravity `agy`, Claude Code) in an iTerm2 split pane, each in its own tmux session, so you can watch and steer it live. Members message each other through tmux; `review` opens a read-only reviewer next to a conversation and hands it that conversation's transcript, whichever CLI wrote it; `quota` and `advise` read each CLI's remaining quota locally and recommend a model for a task; `save` / `restore` bring the whole group back with its conversations. Requires macOS, iTerm2, tmux, python3 ≥ 3.8 and at least one of the three CLIs. The instructions below are in Chinese; follow them as written and **always reply to the user in the user's own language**. Script output is JSON with Chinese messages; translate when relaying. English README: `README.en.md`.

所有操作都通过一个脚本完成，输出是 JSON（`ok: false` 时看 `error`）：

```bash
CREW=<本 skill 所在目录>/scripts/crew.py   # 例如 ~/.claude/skills/crew/scripts/crew.py
python3 $CREW <子命令> ...
```

`CREW` 用本文件所在目录推出来（Claude Code 里可用 `${CLAUDE_SKILL_DIR}`；从 ClawHub 或其他位置安装时以实际目录为准）。

在项目目录里运行（脚本会向上查找 `.crew.json`）。需要 macOS、iTerm2、tmux、python3（3.8 起，系统自带的即可），以及至少一个 agent CLI。环境有问题先跑 `python3 $CREW doctor`。

这个 skill 在 Claude Code、Codex、agy 里都能用，三处是同一份文件（`~/.codex/skills/crew` 和 `~/.gemini/config/skills/crew` 是指向 `~/.claude/skills/crew` 的软链接），脚本路径统一用上面这个。

参数：`$ARGUMENTS`（Claude Code 会替换成用户输入；在 Codex、agy 里用本次请求中给出的子命令和参数）。为空时按 `spawn` 处理。

## 和 subagent、直接调用比

同样能用上 Claude、codex、agy 三家时（subagent 由 Claude 子任务在命令行里调 `codex exec` / `agy`），三种做法各有所长：

| 维度 | crew + tmux | subagent | 直接调用（codex exec 等） |
|---|---|---|---|
| 能用的模型（Claude / codex / agy） | ✅ ★★★★★ 各自完整的交互会话 | ✅ ★★★ codex、agy 只能一问一答 | ★★★ 只能一问一答 |
| 长期记忆（连着干几天） | ★★★★★ | ★ 每次从零开始 | ★ |
| 用户实时看、随时插手 | ★★★★★ | ★ | ★ |
| 完成、出错会主动通知 | ★★ 靠 `board`、`watch` 补上 | ★★★★★ 系统自带 | ★★★★ 进程退出即结束 |
| 稳定性（断线、窗口被关、模型被换） | ★★ | ★★★★★ | ★★★★ |
| 并行时互不干扰（各自一份代码） | ★★ 共用一个工作目录 | ★★★★★ 可以各开一份 | ★★★ |
| 交接成本（要说清楚背景） | ★★★★★ 成员本来就知道 | ★★ 每次都得写清楚 | ★ |
| 额度分摊（三家订阅都用上） | ★★★★★ | ★★ 编排都算在 Claude 上 | ★★★★ |
| 成员之间互相商量 | ★★★★★ 点对点发消息 | ★ 只能各自向 main 汇报 | — |
| main 的管理负担 | ★★ | ★★★★ | ★★★★ |

| 场景 | 用哪个 |
|---|---|
| 多天、分模块、用户要盯着的项目（每个模块一个长期负责人） | **crew** |
| 一次性、边界清楚的活：审一段代码、查一个问题、读一堆文件给结论 | **subagent** |
| 大批量、无状态的重复调用：逐题判分、逐张标注 | **直接调用**（由某个 crew 成员或脚本在后台批量跑） |

三者可以叠加：crew 成员负责模块，零散任务交给 subagent，批量判定在成员的后台用 `codex exec` 跑。crew 的短板（没有完成通知、怕断线）用 `board`、`watch --nudge` 和成员做完后 `send --to main` 补上。

用户问「crew 和 subagent 有什么区别、该用哪个」时，按上表回答。

## 约定

- **组名** = 项目目录名（小写，非字母数字转成 `-`）。每个成员一个 tmux 会话，名为 `<组名>-<成员名>`，例如 `lego-design`。tmux 会话名是全局的，这个前缀用来避免不同项目的 `design` 撞在一起。
- **main** = 第一次执行 spawn 的那个会话，可以是 Claude Code、Codex 或 agy（脚本从进程链自动识别，`python3 $CREW whoami` 可查看识别结果）。它通常不在 tmux 里，这时组员给它发不了消息，由 main 用 `read` 去读组员的窗格。执行过 `restore` 之后 main 也进 tmux（`<组名>-main`），才能双向通讯。
- **状态文件**：`<项目>/.crew.json`，记录每个成员的 agent、模型、effort、会话 ID、分屏位置。

## spawn：新开一个 agent

1. `python3 $CREW models` 得到菜单：每个已安装 CLI 的前两个模型（按 CLI 自己的顺序，带可用 effort 和 `quota` 剩余额度）。没装的 CLI 不出现。
2. 用户在参数里已经给全（名称、agent、模型、effort）就直接到第 3 步。用户只说了任务（"开个做前端的"）就先跑 `advise`（见下文），把推荐和理由告诉用户，让用户确认或换。否则把菜单列成编号清单（带剩余额度），一次问清三件事：选哪个编号、agent 叫什么名字（如 `design`）、effort（默认 `high`）。让用户用一行回复，例如 `2 design high`。不要用 AskUserQuestion 做多选一（它最多 4 个选项）。剩余额度低于 20% 的选项要标出来。
3. 启动：

   ```bash
   python3 $CREW spawn --name design --agent codex --model gpt-6.2-astra --effort high \
     --main-model <你自己的模型 ID> --main-effort <你自己的 effort>
   ```

   - `--main-model`、`--main-effort` 填你（main）当前运行的模型 ID 和 effort，恢复时 main 用它们启动。Claude Code 的 effort 会自动读取，可以不填；agy 的模型填系列名（如 `gemini-4-neon`）；不确定自己的模型或 effort 就不填，恢复时用该 CLI 的默认值。组员调用 spawn 时不用填。
   - main 是 Codex 时必须以 full access 运行，否则沙箱会拦住 tmux 和 iTerm2 的分屏；恢复时 main 也按 full access 启动。
   - main 是 Codex 时还需要有一个已经在 iTerm2 里运行的 tmux（最简单是在 tmux 里启动 codex）：Codex 的命令由后台守护进程执行，macOS 不允许它直接控制 iTerm2，脚本会改由 tmux 代发分屏请求。
   - 名称只能用小写字母、数字、连字符。
   - 用户口头说的模型（如"astra 62"）对应到 `models` 输出里的 `model` 字段；对不上就问，不要猜一个相近的。
   - 默认分屏位置：第 1 个在 main 右侧，第 2 个在第 1 个下方，第 3 个在 main 下方，之后依次在已有 agent 右侧。要指定位置用 `--from <成员名> --split v|h`（v 左右分，h 上下分）。
   - codex 默认以 full access 启动（`-s danger-full-access -a never`）：执行命令不受沙箱限制，也不请求审批，范围是整台机器；这样它才能连上 tmux 主动给组员发消息。用户明确要求保留沙箱时加 `--sandbox`，此时 codex 不能主动发消息，只能被读取。
4. 脚本会等 agent 就绪、自动确认"信任此文件夹"对话框、给新 agent 发一条说明（组里有谁、怎么发消息），并记录会话 ID。看返回的 `status`：
   - `ready`：成功。告诉用户名称、模型、effort。返回里有 `quota_warning` 时一并转告。
   - `trust_prompt` / `timeout` / `exited`：用 `read` 看窗格里是什么，把情况告诉用户。

## send / read：通讯

```bash
python3 $CREW send --to design "请看一下 SPEC.md 第 3 节，给出修改建议"
python3 $CREW read --name design --lines 80
```

- `send` 会自动加上 `[from <发送者> <时:分>]` 前缀，支持多行。时间是发出时间：排队的消息可能晚到，收件方据此判断先后，旧消息与更新的消息矛盾时以更新的为准。
- 发完消息对方需要时间处理；用 `read` 查看结果。还在生成时过一会儿再读，不要连续快速轮询。
- 给不在 tmux 里的成员发消息会报错（常见于 main 尚未恢复过）。

### 投递方式：不打断用户正在输入的内容

用户可能正在某个窗格的输入框里打字。`send`（以及 `watch --nudge` 发出的消息）按收件方选择投递方式，返回的 `via` 字段说明实际走了哪条：

| 收件方 | 方式 | `via` |
|---|---|---|
| Codex | `codex queue` 放进对方当前对话的队列，不碰输入框；空闲时立即处理，忙时这一轮做完再处理 | `codex-queue` |
| agy | `agy agentapi send-message` 直接送进对话，不碰输入框；agy 窗格不显示收到的原文，crew 在该窗格的 tmux 状态栏提示一行 | `agentapi` |
| Claude，以及上面两种方式不可用时 | 只在对方输入框为空、且 8 秒内没人在该窗格按键时才打字提交 | `typed` |

- 输入框有内容或有人在打字时返回 `via: "queued"`：消息存进 `<项目>/.crew/outbox/<成员>/`，后台进程每 2 秒检查一次，空出来就按顺序发出，对方窗格的状态栏会提示有消息在等。30 分钟仍发不出就移到 `outbox/<成员>/expired/`。不需要重发。
- `via: "left_in_box"`：粘贴的瞬间用户刚好开始打字，消息留在输入框里没按回车，由用户决定发不发。
- agy 的通道要先登记：agy 成员每次运行任何 crew 命令时，脚本自动记下它的会话地址（`~/.cache/crew/agy/`，仅本人可读）。新开时的说明消息会让它先运行一次 `whoami`；恢复后地址会变，`restore` 会提示它重新登记。登记前或地址失效时自动改用打字方式。
- `doctor` 会检查 `codex queue` 和 `agy agentapi` 在本机能否使用。

### 点对点：组员之间直接联系，也可以跨组

任何成员都可以直接给任何成员发消息，不必经 main 转。收到 `[from X …]` 的消息，回复就是 `send --to X`。

**默认这样分工沟通**，main 只看结论，不当传话筒：

- 交接、发现、复现路径、修法、测试结果，直接发给负责的那个成员（例如 coder 出版后直接交 review，review 的意见直接回 coder）。
- main 需要知道的结论，用 `--cc main` 抄送一句：main 收到 `[cc from coder 17:42 → review] <一句话>`，不收全文。适合：交付物完成、评审通过或不通过、阶段结束、卡住了。
- 需要用户或 main 决定的事（范围变化、例外、花钱、有风险的操作）仍然先问 main，不靠点对点商量定下来。
- 消息里写明对象的版本或编号；推翻自己说过的话写“取代 <时:分> 那条”。

```bash
# 同组：直接写对方名字
python3 $CREW send --to review "实现在 src/parser.py，请看边界情况：……"
# 直接交接，同时给 main 抄送一句结论（--summary 不填时用正文开头）
python3 $CREW send --to review --cc main --summary "parser v3 已交复核" "v3 在 work/v3，变更见 CHANGES.md：……"
# 看谁跟谁说了什么（main 用它代替逐条转述）
python3 $CREW log --text            # 最近 20 条；--with <成员> 只看涉及某人的；--n 0 看全部
# 跨组：--dir 指向对方组的项目目录（在自己的项目目录里运行，不要先 cd 过去）
python3 $CREW send --dir ~/Documents/other-project --to server "这边是 app 组的 design：……"
```

- 跨组时对方看到的发送者是 `[from <你的组>/<你的名字>]`，后面附一句回复方式（`crew send --dir <你的项目目录> --to <你的名字>`），照着就能回。如果先 `cd` 到对方目录再发，脚本认不出你的组，只能显示 tmux 会话名（如 `app-design`）。
- 每次 `send` 在 `<项目>/.crew/messages.jsonl` 记一行：时间、发件人、收件人、抄送、投递方式和正文第一行（最多 200 字，有 `--summary` 时记它）。`board --text` 末尾显示最近 5 条，`log` 看更多。全文只在收件方的对话里。
- 抄送对象不在 tmux 里时，正文照常送达，返回的 `cc` 里该对象标 `not_in_tmux`。
- 点对点只是传话，不改分工和权限：需要用户决定的事仍然经 main 汇总；改动对方模块的代码、配置或线上服务，仍由对方负责人做；涉及接口、约定或要花钱的事，商量完抄送 main 一句结论。
- 收到别组的请求，先确认是不是对方组的 main 批准过的任务；拿不准就问发件人所在组的 main（`send --dir <它的目录> --to main`）。

## review：请另一个 agent 审阅对话

用户觉得当前对话可能有幻觉、想让别的模型挑错时用，例如 `/crew review astra 6.2`、"让 opus 审一下这段对话"、"我怀疑你刚才在编"。审阅者在旁边的窗格里只读地看这段对话，意见写在它自己的窗格，不插手原对话。

```bash
python3 $CREW review --model gpt-6.2-astra [--effort xhigh] [--focus "用户怀疑的点"] \
  --main-model <你自己的模型 ID> --main-effort <你自己的 effort>
```

- 模型照 `models` 输出的 `model` 字段对应（"astra 6.2" 是 `gpt-6.2-astra`），对不上就问，不要猜。`--agent` 可省，脚本按模型名找对应的 CLI。
- effort 默认 high；用户要的低于 high 时会被提到 high（返回 `effort_raised`，告诉用户）。
- 默认审阅**调用者自己**的对话：在谁的窗格里收到这个请求，就审谁。用户点名审别的成员时加 `--of <成员名>`。用户说了怀疑哪里，把原话放进 `--focus`。
- 脚本会：把对话导出到 `<项目>/.crew/review/<审阅者>/transcript.md`（三家 CLI 的记录统一成同一种 Markdown）；在被审 agent 的窗格旁分屏（默认左右分，`--split h` 上下分，`--from <成员>` 换一个窗格分）；在被审 agent 的工作目录里只读启动审阅者；把审阅任务发给它。审阅者默认叫 `review-<被审者>`，和普通成员一样记在 `.crew.json` 里，`save` / `restore` 时一起恢复，恢复后仍是只读。
- 只读方式（返回的 `readonly`）：Codex 用 read-only 沙箱，写文件和联网的命令会被拦；Claude 用 plan 模式，并禁用 Edit / Write / NotebookEdit 和 ExitPlanMode；agy 用 plan 模式。审阅者执行 `send` 会被拒绝。
- 启动后告诉用户审阅者的名称、模型和 effort、只读方式。然后**照常继续原来的工作，不要等它，也不要去读它的窗格再据此改口**：采不采纳由用户决定。用户让你看审阅意见时，再用 `read --name <审阅者>`。
- 用户想让审阅者看后来的进展，直接在审阅者窗格里说"看一下新进展"，它知道怎么读取新增的轮次。
- 不再需要时：`tmux kill-session -t <组名>-<审阅者>`，再从 `.crew.json` 的 `members` 里删掉。
- 不在组里的会话（`guest`）也能审阅自己的对话，审阅者以 `review-<CLI 名>` 加入该目录的组。

`python3 $CREW transcript [--of <成员> | --agent <cli> --session-id <ID>] [--from N]`：把一段对话按同样的格式打印到标准输出（不写任何文件），默认是调用者自己的对话。

### 限制

- 导出里每条工具输出超过 1500 字只留开头和结尾，思考过程不导出（Codex 的推理是加密的，本来就读不到）。需要全文时读原始记录，导出文件开头写了路径。
- 被审 agent 执行 `/clear` 或换了对话后，审阅者看的仍是原来那段；要审新对话就重开一个审阅者。
- agy 的记录里没有工作目录，脚本从它的 tmux 窗格或进程读取，都读不到时用组目录（返回的 `cwd_from` 说明来源）。
- Claude 审阅者：Edit / Write 是禁用的；Bash 里的写命令靠 plan 模式挡，测试中都是模型自己拒绝，权限层一定会拦截这点没有验证。
- 导出文件包含整段对话和工具输出，放在项目的 `.crew/` 下；项目用 git 时把 `.crew/` 加进 `.gitignore`。

## advise / quota：按任务和额度选模型

```bash
python3 $CREW advise --task frontend        # 推荐 + 候选清单和理由
python3 $CREW quota                         # 三家剩余额度（10 分钟缓存，--refresh 强制重读）
```

- 任务类型在 `defaults.json` 的 `tasks` 里（frontend、coding、agentic、review、writing、vision、research、3d、labeling），每个对应排行榜的若干分类。用户说的任务对不上就选最接近的，并说明选了哪个。
- 规则（返回的 `rule` 字段）：剩余额度 ≥ `min_quota`（默认 20%）且与最高分相差 ≤ `elo_margin`（默认 50，约等于 57% 胜率）的候选里，选单次成本最低的；用户偏好（`prefer`）排在最前；额度不足的仍列出但排最后。没有排行分类的任务（如 3d、labeling）只按偏好和额度排序。
- 汇报时给出推荐、它的 `why`，以及一两个备选；不要只报模型名。
- 默认只在菜单（每个 CLI 前两个）里选，`--all` 考虑全部模型。
- 额度读不到时显示为未知，不阻止 spawn。

### 个人偏好：`~/.config/crew/roles.json`

用户说"X 适合做 Y""以后 Y 都用 X""别给组员用 Z"时，写进这个文件（没有就新建），不要改 skill 目录里的 `defaults.json`：

```json
{
  "tasks": {
    "3d":       {"prefer": ["gpt-6.2-astra"]},
    "frontend": {"prefer": ["gemini-4-neon", "gemini-4-carbon"]},
    "slides":   {"label": "做幻灯片", "arena": ["webdev"], "prefer": []}
  },
  "policy": {"min_quota": 20, "elo_margin": 50, "avoid_for_members": []},
  "claude_models": [["fable", "Claude Fable（最新）"], ["opus", "Claude Opus（最新）"]]
}
```

`tasks` 可以覆盖已有任务，也可以新增；`prefer` 和 `avoid` 按模型名的子串匹配。`claude_models` 替换 Claude 的菜单（别名始终指向该系列最新版本）。

### 排行榜：`~/.config/crew/rankings.json`

`python3 $CREW rankings` 查看状态；`rankings show [分类键]` 列出快照里的排名（`in_menu` 标出菜单里对应的模型），用户要看排行榜时用它，并注明抓取日期。返回 `stale: true`（没有，或超过 30 天）时，如果用户在让你挑模型，先更新：

1. 用你的网页读取工具打开 https://arena.ai/leaderboard 及需要的分类页。脚本自己不联网（该站会拒绝脚本请求）。
2. 按返回的 `schema` 写一个 JSON：`fetched` 填今天日期，`categories` 的键用下表，每个分类至少记录前几名和菜单里各模型的 `name`（照抄页面上的名字，含括号里的 effort）、`rank`、`score`，页面给了单次成本就填 `cost`（美元）。页面没有的不要编。
   | 页面上的名称 | 键 |
   |---|---|
   | Agent Arena Index / Work / Coding / Chat / Task Outcome / Steering / Tool Use Index | agent / work / coding / chat / task-outcome / steering / tool-use |
   | Text / Vision / Document / Search | text / vision / document / search |
   | WebDev / Image-to-WebDev | webdev / image-to-webdev |
3. `python3 $CREW rankings import <文件>`，格式不对会报出哪一项。
4. 读不到页面就跳过，`advise` 会只按额度和偏好推荐，并告诉用户排行数据缺失或过期。

## doctor

`python3 $CREW doctor`：检查 macOS、python3、tmux、iTerm2、各 CLI 及其模型列表、三家额度能否读到、排行榜和个人配置。CLI 升级后行为不对时先跑它，把结果给用户（或贴到 issue）。

## 权限与隐私

- **Codex 组员默认 full access**（`-s danger-full-access -a never`）：不受沙箱限制、不请求审批，范围是整台机器。这是组员能通过 tmux 主动发消息的前提；不需要时用 `--sandbox`。第一次给用户开 Codex 组员时说明这一点。
- **额度只在本机读取**，不联网、不上传：
  - Codex：读 `~/.codex/sessions/` 下最近的会话记录里的 `rate_limits` 事件；
  - Claude Code：读 `~/.claude.json` 里 `/usage` 的缓存（只用 `cachedUsageUtilization` 和账户 ID 做匹配）；缓存超过 10 分钟时，在隐藏终端里启动一次 `claude -- /usage`（关闭 hooks、MCP 和工具，不发送对话）刷新；
  - agy：在隐藏终端里启动一次 `agy`，用 `--settings` 临时注入状态栏命令（指向本 skill 的 `advise.py`），读取它交给状态栏的额度数据，不发送对话；
  - 两个探测都在 crew 自己的空目录 `~/.cache/crew/probe` 里运行，首次会自动确认"信任此文件夹"。
  - `CREW_NO_QUOTA=1` 关闭以上全部读取。
- **排行数据**只由 main 用自己的网页工具读取，脚本不联网。
- **review** 会读取被审对话在本机的记录（`~/.claude/projects/`、`~/.codex/sessions/`、`~/.gemini/antigravity-cli/brain/`），导出到项目内的 `.crew/review/`，不上传。
- 写入的文件：项目内 `.crew.json`、`.crew/`（含消息记录 `messages.jsonl`，只记每条消息的第一行）、`<组名>-crew.command`；用户目录 `~/.config/crew/`（偏好、排行）和 `~/.cache/crew/`（额度缓存）。
- Claude Code 里，frontmatter 的 `allowed-tools` 让本 skill 的脚本命令和读取 arena.ai 不必逐次确认；Codex、agy 按各自的权限设置处理。


## board / task：任务看板

用户问「大家在忙什么」「还有哪些事在排」「走到哪一步了」「额度还剩多少」时，运行：

```bash
python3 $CREW board --text          # 每个成员：忙/空闲/离线、现在做什么、排期
python3 $CREW board --text --dir ~/Documents/other-project   # 看别的组
```

末尾还列出最近 5 条组内消息（谁发给谁、第一行）。「忙/空闲」是从窗格读出来的（是否在生成）；「现在 / 排期」来自各成员自己登记的任务，存在 `<项目>/.crew/tasks.json`。每行还带该成员所用 CLI 的最紧剩余额度（低于 20% 标 ⚠），末尾列出三家全部额度和重置时间（本机时区，读法同 `quota`）；不想读额度加 `--no-quota`。

```bash
python3 $CREW task --now "重写解析器" --next "补单元测试" --next "性能对比"
python3 $CREW task --done                    # 做完当前这件
python3 $CREW task --clear-next --next "…"   # 重排排期
python3 $CREW task --for review --now "…"    # 只有 main 能替别人登记
```

- 成员接到新任务、做完一件、排期变了，都用 `task` 更新自己的一行；main 派任务时可以先替对方登记。
- 给用户看时用 `--text` 的输出原样转述；登记时间很久没更新的，先 `read` 对方窗格核实再说。

工作流程链条（全组从现在到交付的关键步骤）由 main 维护，`board` 显示在成员列表之后：

```bash
python3 $CREW flow --clear --add "需求定稿@design" --add "实现@coder" --add "评审@review"
python3 $CREW flow --status 2 doing          # todo / doing / done / blocked
python3 $CREW flow --remove 3
python3 $CREW flow                           # 只看流程（JSON）
```

- 每步一个短语，`@负责人` 可省，也可以写「用户」或「a/b」。`board` 把未完成的步骤连成一行箭头链（`▶进行中、▶并行 → 下一步 → …`，⏸ 表示卡住），已完成的收在下面一行。组员只能读，改动由 main 做；关键路径变了（新增修正、某步卡住、要用户决定）就更新，让用户一眼看出卡在哪一步、下一个轮到谁。

- **断线停住的检测**：`python3 $CREW watch` 找出「刚报过连接错误（API Error、ECONNRESET、No response 等）、停在提示符上」的成员；加 `--nudge` 会给有登记任务的成员发一句「从断点继续」。main 可以用 `/loop 20m` 或定时唤醒定期跑 `watch --nudge`，只有发现停住时才需要处理。

## status

`python3 $CREW status`：每个成员是否在 tmux 里、所在 tty、已保存的会话 ID 和当前实际的会话 ID。

## save：保存整组

```bash
python3 $CREW save --main-model <你自己的模型 ID> --main-effort <你自己的 effort>
```

- 重新读取每个窗格当前的会话 ID（成员执行过 `/clear` 或新开对话后 ID 会变），更新 `.crew.json`。
- 在项目目录生成 `<组名>-crew.command`，双击即可恢复。
- 把返回的 `updated`（ID 有变化的成员）和 `missing_session_id`（没有会话 ID、恢复时会开新对话的成员）告诉用户。

## restore：恢复

用户双击 `<组名>-crew.command`，或运行 `python3 $CREW restore --dir <项目目录>`。

- 该组窗口已经开着：切换过去。
- 否则新开一个 iTerm2 窗口，main 在 `<组名>-main` 里按会话 ID 恢复，其余成员按保存的分屏顺序依次恢复，各自带上原来的模型和 effort。
- tmux 会话还活着（只是窗口关了）时直接接回去，不会重启 agent。
- **main 的原窗口还开着时会拒绝恢复**：同一个对话不能被两个进程同时写。所以不要在 main 自己的会话里替用户执行 restore；告诉用户先退出当前这个窗口，再双击 `.command`。

## 已知限制

- 只恢复分屏结构，不恢复窗格的精确尺寸。
- 成员刚 `/clear` 还没说过话就保存，记录的是一个空对话的 ID，恢复时可能找不到对话；让它先回一句话再保存。
- Codex（0.171 起）的命令由后台守护进程执行，脚本靠 `CODEX_THREAD_ID` 和启动时注入的 `CREW_MEMBER` 标记识别调用方。Codex 组员执行 `/clear` 后，新的会话 ID 要等它下一次用 `send` 发消息时才会记录；保存前让它给任意组员发一条消息。
- main 是 Codex 且不在 tmux 里时，它的窗口是按工作目录和启动时间推断的；同一目录开着多个不属于本组的 Codex 窗口时可能分屏到错的窗口，用 `whoami` 核对 `tty`。
- 一个组只有一个 main。脚本从当前目录向上找最近的 `.crew.json`，所以在已有组的目录或其子目录里，另一个不属于该组的会话会被识别为 `guest`（`whoami` 可见）：它不能 `spawn` 或 `save`（可以 `review` 自己的对话）。要在子目录另建一个独立的组，用 `spawn --here`。
- 没有"移除成员"命令：关闭某个 agent 用 `tmux kill-session -t <组名>-<成员名>`，再手动把它从 `.crew.json` 的 `members` 里删掉。
