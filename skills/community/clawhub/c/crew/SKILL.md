---
name: crew
description: Split the current cmux or iTerm2 pane and start another coding agent (Codex, Antigravity agy or Claude Code, any model and effort) in its own tmux session. Members message each other; wait for one to finish and see what it changed; open a read-only reviewer that checks a conversation for hallucinations, across CLIs; read each CLI's remaining quota and recommend a model per task; save and restore the whole group with its conversations; keep a roster of all members, retire one with a handover card, rehire it later. macOS. Use for /crew ($crew in Codex) or requests like open a codex agent, message design, review this conversation, which model for frontend, show quota, save or restore the crew. 在 cmux 或 iTerm2 分屏新开 agent（codex / agy / claude，可指定模型和 effort），组员互发消息，等成员做完并看它改了什么，开只读审阅者查幻觉，读取额度并推荐模型，保存与恢复整组，查看通讯录，让成员带交接卡退役、以后再接手。用户运行 /crew，或说新开一个 agent、给 design 发消息、等它做完告诉我、看看它改了什么、让 astra 审一下这段对话、怀疑有幻觉、做前端用哪个模型、看看额度、保存或恢复 agent 组、看通讯录、让 design 退役或回来时使用。
version: 3.0.3
argument-hint: "[spawn [name] [agent] [model] [effort] | send <name> <text> | read <name> | wait [name] | changes <name> | log | inbox | remove <name> | roster | role [text] | card [name] | retire <name> | rehire <name> | review <model> [effort] | transcript | models | advise <task> | quota | board | task | flow | watch | status | whoami | save | restore | doctor]"
allowed-tools:
  - Bash(python3 ~/.claude/skills/crew/scripts/crew.py *)
  - Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/crew.py *)
metadata:
  openclaw:
    emoji: "👥"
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

> **English overview.** crew opens another agent CLI (Codex, Antigravity `agy`, Claude Code) in a cmux or iTerm2 split pane, each in its own tmux session, so you can watch and steer it live. Members message each other through tmux; `review` opens a read-only reviewer next to a conversation and hands it that conversation's transcript, whichever CLI wrote it; `quota` and `advise` read each CLI's remaining quota locally and recommend a model for a task; `save` / `restore` bring the whole group back with its conversations. Requires macOS, cmux or iTerm2, tmux, python3 ≥ 3.8 and at least one of the three CLIs. The instructions below are in Chinese; follow them as written and **always reply to the user in the user's own language**. Script output is JSON with Chinese messages; translate when relaying. English README: `README.en.md`.

所有操作都通过一个脚本完成，输出是 JSON（`ok: false` 时看 `error`）：

```bash
CREW=<本 skill 所在目录>/scripts/crew.py   # 例如 ~/.claude/skills/crew/scripts/crew.py
python3 $CREW <子命令> ...
```

`CREW` 用本文件所在目录推出来（Claude Code 里可用 `${CLAUDE_SKILL_DIR}`；从 ClawHub 或其他位置安装时以实际目录为准）。

在项目目录里运行（脚本会向上查找 `.crew.json`）。需要 macOS、cmux 或 iTerm2（按当前窗格自动选择）、tmux、python3（3.8 起，系统自带的即可），以及至少一个 agent CLI。环境有问题先跑 `python3 $CREW doctor`。

这个 skill 在 Claude Code、Codex、agy 里都能用，三处是同一份文件（`~/.codex/skills/crew` 和 `~/.gemini/config/skills/crew` 是指向 `~/.claude/skills/crew` 的软链接），脚本路径统一用上面这个。

参数：`$ARGUMENTS`（Claude Code 会替换成用户输入；在 Codex、agy 里用本次请求中给出的子命令和参数）。为空时按 `spawn` 处理。

## 按需阅读

下面这些内容放在单独的文件里（路径相对本文件所在目录），用到时先用读文件工具读对应的那份，不用每次都读：

| 文件 | 什么时候读 |
|---|---|
| `references/review.md` | 用户要审阅对话（`review`）或导出对话（`transcript`） |
| `references/models.md` | 推荐模型的规则、任务类型、改个人偏好（`roles.json`） |
| `references/work.md` | 交办之后等结果、看成员改了什么（`wait`、`changes`）的细节 |
| `references/roster.md` | 用户要看通讯录（`roster`），或让成员写交接卡、退役、重新上岗（`card`、`retire`、`rehire`）。**退役和重新上岗前必读** |
| `references/messaging.md` | 投递方式的细节、agy 通道登记、跨组发消息 |
| `references/save-restore.md` | 保存、恢复出问题，或用户问细节、已知限制 |
| `references/cmux.md` | 在 cmux 里使用：侧栏、通知、消息和恢复的差别，或 cmux 里出问题 |
| `references/privacy.md` | 用户问权限、隐私、读写了哪些文件 |
| `references/compare.md` | 用户问 crew 和 subagent、直接调用有什么区别、该用哪个 |

## 约定

- **组名** = 项目目录名（小写，非字母数字转成 `-`）。每个成员一个 tmux 会话，名为 `<组名>-<成员名>`，例如 `lego-design`。tmux 会话名是全局的，这个前缀用来避免不同项目的 `design` 撞在一起。
- **main** = 第一次执行 spawn 的那个会话，可以是 Claude Code、Codex 或 agy（脚本从进程链自动识别，`python3 $CREW whoami` 可查看识别结果）。它通常不在 tmux 里，这时组员发给它的消息存进收件箱（见 inbox），main 也可以用 `read` 去读组员的窗格。执行过 `restore` 之后 main 也进 tmux（`<组名>-main`），消息直接送达。
- **状态文件**：`<项目>/.crew.json`，记录每个成员的 agent、模型、effort、会话 ID、分屏位置。
- **git**：项目是 git 仓库时，spawn、review、save 会把 `.crew.json`、`.crew/`、`*-crew.command` 写进 `.git/info/exclude`（只在本机生效，不改 `.gitignore`），它们不会出现在 `git status` 里。确实要提交 `.crew.json` 时用 `git add -f`。

## spawn：新开一个 agent

1. `python3 $CREW models` 得到菜单：每个已安装 CLI 的前两个模型（按 CLI 自己的顺序，带可用 effort 和 `quota` 剩余额度）。没装的 CLI 不出现。
2. 用户在参数里已经给全（名称、agent、模型、effort）就直接到第 3 步。用户只说了任务（"开个做前端的"）就先跑 `advise`（见下文），把推荐和理由告诉用户，让用户确认或换。否则把菜单列成编号清单（带剩余额度），一次问清三件事：选哪个编号、agent 叫什么名字（如 `design`）、effort（默认 `high`）。让用户用一行回复，例如 `2 design high`。不要用 AskUserQuestion 做多选一（它最多 4 个选项）。剩余额度低于 20% 的选项要标出来。
3. 启动：

   ```bash
   python3 $CREW spawn --name design --agent codex --model gpt-6.2-astra --effort high \
     --main-model <你自己的模型 ID> --main-effort <你自己的 effort>
   ```

   - `--main-model`、`--main-effort` 填你（main）当前运行的模型 ID 和 effort，恢复时 main 用它们启动。Claude Code 的 effort 会自动读取，可以不填；agy 的模型填系列名（如 `gemini-4-neon`）；不确定自己的模型或 effort 就不填，恢复时用该 CLI 的默认值。组员调用 spawn 时不用填。
   - main 是 Codex 时必须以 full access 运行，否则沙箱会拦住 tmux 和分屏；恢复时 main 也按 full access 启动。
   - main 是 Codex 且在 iTerm2 里时，还需要有一个已经在 iTerm2 里运行的 tmux（最简单是在 tmux 里启动 codex）：Codex 的命令由后台守护进程执行，macOS 不允许它直接控制 iTerm2，脚本会改由 tmux 代发分屏请求。在 cmux 里没有这个要求。
   - 名称只能用小写字母、数字、连字符。
   - 知道这个成员负责什么时加 `--role "<一句话>"`，它显示在通讯录里；之后可用 `role` 修改。
   - 成员共用一个工作目录。给会改代码的成员分工时，在交办的话和 `--role` 里写明各自负责的目录或文件，不要让两个成员同时改同一个文件。
   - 用户只说系列名（`astra`、`neon`、`opus`）时原样传给 `--model`，脚本取该 CLI 列出的最新版，返回的 `model` 是实际用的那个，转告用户。说了版本（如"astra 62"）就对应到 `models` 输出里的 `model` 字段；对不上就问，不要猜一个相近的。
   - 默认分屏位置：第 1 个在 main 右侧，第 2 个在第 1 个下方，第 3 个在 main 下方，之后依次在已有 agent 右侧。要指定位置用 `--from <成员名> --split v|h`（v 左右分，h 上下分）。
   - codex 默认以 full access 启动（`-s danger-full-access -a never`）：执行命令不受沙箱限制，也不请求审批，范围是整台机器；这样它才能连上 tmux 主动给组员发消息。用户明确要求保留沙箱时加 `--sandbox`，此时 codex 不能主动发消息，只能被读取，但 MCP 工具调用会在它的窗格里请用户批准。
   - **Codex 组员和 MCP**：`-a never` 下，需要批准的 MCP 工具调用会被直接拒绝，不会询问。用户明确要某个组员不经询问使用某个 MCP 服务时，加 `--mcp-approve <服务名>`（可重复；只限 Codex 配置文件里的服务，插件自带的不行），只对这个组员生效，恢复时保留。不要自己决定加它：它让该组员不经询问就能调用这个服务的全部工具。
4. 脚本会等 agent 就绪、自动确认"信任此文件夹"对话框、给新 agent 发一条说明（组里有谁、怎么发消息），并记录会话 ID。看返回的 `status`：
   - `ready`：成功。告诉用户名称、模型、effort。返回里有 `quota_warning`、`mcp_note` 时一并转告。
   - `dialog`：CLI 启动时弹出了一个需要用户选择的问题，crew 不会替用户选，说明消息也没有发出。用 `read` 看是什么问题，请用户在窗格里处理，然后用 `send` 告诉它组里有谁。
   - `trust_prompt` / `timeout` / `exited`：用 `read` 看窗格里是什么，把情况告诉用户。

## send / read：通讯

```bash
python3 $CREW send --to design "请看一下 SPEC.md 第 3 节，给出修改建议"
python3 $CREW read --name design --lines 80
```

- `send` 会自动加上 `[from <发送者> <时:分>]` 前缀，支持多行。时间是发出时间：排队的消息可能晚到，收件方据此判断先后，旧消息与更新的消息矛盾时以更新的为准。
- 发完消息对方需要时间处理：用 `wait` 等结果（见下），不要反复 `read` 轮询。
- 发给不在 tmux 里的 main（没 restore 过时的常态）的消息存进 main 的收件箱（`via: "inbox"`），`--cc main` 也一样；发给其他不在 tmux 里的成员会报错。

### 投递与点对点（要点）

- 返回的 `via` 说明怎么送达：`codex-queue`、`agentapi`、`typed` 都是已送达；`queued` 是对方正在打字，消息已排队、空出来自动补发，不要重发；`left_in_box` 是消息留在对方输入框里没按回车，由对方决定发不发；`inbox` 是存进了 main 的收件箱；`cmux` 是经 cmux 送达、没碰输入框。
- 组员之间直接对接，main 只看结论：交接、发现、修法直接发给负责的成员；需要 main 知道的结论用 `--cc main` 抄送一句（`--summary` 指定这一句）；需要用户或 main 决定的事（范围、例外、花钱、有风险的操作）仍先问 main。
- `python3 $CREW log --text` 看谁跟谁说了什么（最近 20 条，`--with <成员>` 只看涉及某人的）。
- 各投递方式的细节、agy 通道登记、跨组发消息（`--dir`）见 `references/messaging.md`。

## wait / changes：等结果、看改动

交办之后这样做，不要反复 `read`：

- **你是 Claude**：用后台命令（Bash 的 `run_in_background`）运行 `python3 $CREW wait`，然后结束这一轮。有成员做完、要用户处理或停住时命令退出，你会被自动叫醒。`--all` 等全部做完。
- **你是 Codex 或 agy，并且是 main**：运行 `python3 $CREW wait --notify`，然后结束这一轮。结果会以 `[from crew-wait 时:分]` 消息发给你。
- 返回的 `events` 里有每个成员的结果（`event`）和它最后说的话（`said`）。`needs_user` 是窗格里有审批或选择框，告诉用户去处理；`interrupted` 是用户中断的，先问用户，不要自动重发。`finished` 只表示一轮结束，先看 `said` 再判断任务是否完成。
- 验收时运行 `python3 $CREW changes <成员>`：列出交办以来改了哪些文件，diff 存成文件。用户想看就加 `--open`，在它旁边打开。共用一个目录，同期其他人的改动也在里面（见 `also_working`），不要全算在它头上。

所有 `event` 的含义、选项和限制见 `references/work.md`。

## inbox / remove：收件箱与成员管理

- **收件箱**：main 不在 tmux 里时，组员发给它的消息（含 `--cc main`）存在 `<项目>/.crew/inbox/main.jsonl`。任何 crew 命令的返回里出现 `main_inbox_unread: N`（`board --text` 也会显示一行 ✉）时，main 运行 `python3 $CREW inbox --text` 读取并处理：读过即标为已读，`--all` 连已读的一起看，`--keep` 不标已读。组员看到这个字段不用理会。
- **移除成员**：`python3 $CREW remove <名称>`，只有 main 能用：关掉它的 tmux 会话（还开着的话），把它移出组，清掉它的任务登记和排队中的消息。它的记录和导出的对话留在通讯录里，以后可以 `rehire`；确实什么都不留时加 `--forget`。不能移除 main。**重启电脑后所有成员都会显示为不在**，那时应先 `restore`，不要移除。
- 移除前先告诉用户要移走谁。成员做过实事、以后可能还要接着做时，用 `retire` 而不是 `remove`（见下一节）。

## roster / card / retire / rehire：通讯录与交接

通讯录记这台机器上 crew 开过的所有组和成员，放在项目之外（`~/.config/crew/`），成员有变动时自动更新，不用手动登记。

- **查看**：`python3 $CREW roster --text` 得到每组一张 Markdown 表（成员、职责、CLI · 模型、状态、对话记录、有没有交接卡），原样转述给用户。
- **从通讯录删除**：`python3 $CREW roster --forget <组>` 或 `<组>/<成员>`，只动通讯录、不动项目，删掉的东西在回收站留 30 天，`roster --restore <id>` 撤销。删之前告诉用户要删哪些。
- **职责**：`python3 $CREW role "<一句话>"` 写自己的，main 用 `role --for <名称> "…"` 替别人写。
- **退役**：`python3 $CREW retire <名称>`（main 专用）先让成员写交接卡，再导出对话、关会话，记录留在通讯录。**最长等 6 分钟：Claude Code 里给 Bash 设 `timeout: 400000`**；被打断了再运行一次即可，不会重复要求。返回 `retired: null` 表示没拿到可用的卡，成员还在。
- **重新上岗**：`python3 $CREW rehire <名称>` 开一个新对话接这个角色，只读交接卡，不带旧对话。它会先说出自己理解的职责和下一步，**把这段话转述给用户核对**，再交办。
- `card`（让成员写或更新交接卡）、`roster --scan`（补登记已有的组）、`roster --archive`（把还在 CLI 里的对话都导出备份，CLI 会自己删旧对话）、删除的细节、各状态的含义和限制见 `references/roster.md`。**执行 retire、rehire 前先读它。**

## review：请另一个 agent 审阅对话

用户怀疑对话有幻觉、想让别的模型挑错时用，例如 `/crew review astra 6.2`、"让 opus 审一下这段对话"、"我怀疑你刚才在编"。**执行前先读 `references/review.md`**：参数、只读方式、启动后该做和不该做的事都在那里。

## advise / quota：按任务和额度选模型

```bash
python3 $CREW advise --task frontend        # 推荐 + 候选清单和理由
python3 $CREW quota                         # 三家剩余额度（10 分钟缓存，--refresh 强制重读）
```

- 规则：用户为这类任务指定的模型优先（写在 `~/.config/crew/roles.json`，同一系列取最新版），其余按剩余额度从高到低，额度低于 20% 的排最后。任务类型有 `main`（统筹）、`coding`、`frontend`、`eval`（评测）、`review` 等；用户说的对不上就选最接近的，并说明选了哪个。
- 汇报时给出推荐、它的 `why`，以及一两个备选；不要只报模型名。额度读不到时显示为未知，不阻止 spawn。
- 用户说“X 适合做 Y”“以后 Y 都用 X”时写进 `roles.json`。写法、全部任务类型和选项见 `references/models.md`，改偏好前先读它。

## board / task：任务看板

用户问「大家在忙什么」「还有哪些事在排」「走到哪一步了」「额度还剩多少」时，运行：

```bash
python3 $CREW board --text          # 每个成员：忙/空闲/离线、现在做什么、排期
python3 $CREW board --text --dir ~/Documents/other-project   # 看别的组
```

输出是 Markdown，依次为：

1. **成员表**：每个成员一行，列出成员、状态（忙 / 空闲 / 等你处理 / 离线）、CLI · 模型、额度、现在、排期、更新于。审阅者在名字后注明「只读审阅 X」；模型被换了的，表下另起一行标出。
2. **关键路径**：`flow` 的箭头链，见下文。设置过才显示。
3. **最近消息**：最近 5 条组内消息（谁发给谁、第一行）。有记录才显示。
4. **剩余额度**：本机装了的每个 CLI 的全部额度和重置时间（组里没用到的也列，方便决定下一个开谁；本机时区，读法同 `quota`），表格形式。

「忙/空闲」是从窗格读出来的（是否在生成），「等你处理」表示窗格里有选择框在等用户；「现在 / 排期」来自各成员自己登记的任务，存在 `<项目>/.crew/tasks.json`。成员表的「额度」是该成员所用 CLI 最紧的一项，低于 20% 标 ⚠；不想读额度加 `--no-quota`。

```bash
python3 $CREW task --now "重写解析器" --next "补单元测试" --next "性能对比"
python3 $CREW task --done                    # 做完当前这件
python3 $CREW task --clear-next --next "…"   # 重排排期
python3 $CREW task --for review --now "…"    # 只有 main 能替别人登记
```

- 成员接到新任务、做完一件、排期变了，都用 `task` 更新自己的一行；main 派任务时可以先替对方登记。
- 给用户看时把 `--text` 的输出原样贴出（它已经是 Markdown 表格，不要再改写成别的格式）；登记时间很久没更新的，先 `read` 对方窗格核实再说。

工作流程链条（全组从现在到交付的关键步骤）由 main 维护，`board` 显示在成员列表之后：

```bash
python3 $CREW flow --clear --add "需求定稿@design" --add "实现@coder" --add "评审@review"
python3 $CREW flow --status 2 doing          # todo / doing / done / blocked
python3 $CREW flow --remove 3
python3 $CREW flow                           # 只看流程（JSON）
```

- 每步一个短语，`@负责人` 可省，也可以写「用户」或「a/b」。`board` 把未完成的步骤连成一行箭头链（`▶进行中、▶并行 → 下一步 → …`，⏸ 表示卡住），已完成的收在下面一行。组员只能读，改动由 main 做；关键路径变了（新增修正、某步卡住、要用户决定）就更新，让用户一眼看出卡在哪一步、下一个轮到谁。

- **断线停住的检测**：`python3 $CREW watch` 找出「刚报过连接错误（API Error、ECONNRESET、No response 等）、停在提示符上」的成员；加 `--nudge` 会给有登记任务的成员发一句「从断点继续」。main 可以用 `/loop 20m` 或定时唤醒定期跑 `watch --nudge`，只有发现停住时才需要处理。返回的 `waiting_for_user` 是窗格里有审批或选择框在等用户的成员，告诉用户去处理，不要替他选。

## status

`python3 $CREW status`：每个成员是否在 tmux 里、所在 tty、已保存的会话 ID 和当前实际的会话 ID。

## save / restore：保存与恢复

```bash
python3 $CREW save --main-model <你自己的模型 ID> --main-effort <你自己的 effort>
```

- save 重新读取各成员的会话 ID，并在项目目录生成可双击恢复的 `<组名>-crew.command`。把返回的 `updated`（ID 有变化的成员）和 `missing_session_id`（恢复时会开新对话的成员）告诉用户。
- **不要在 main 自己的会话里替用户执行 restore**：main 的原窗口还开着时恢复会被拒绝。让用户先退出当前窗口，再双击 `.command`。
- 详细行为和已知限制见 `references/save-restore.md`。

## doctor

`python3 $CREW doctor`：检查 macOS、python3、tmux、cmux、iTerm2、各 CLI 及其模型列表、三家额度能否读到、个人配置。CLI 升级后行为不对时先跑它，把结果给用户（或贴到 issue）。

## 权限与隐私（要点）

- **Codex 组员默认 full access**（`-s danger-full-access -a never`）：不受沙箱限制、不请求审批，范围是整台机器；需要批准的 MCP 工具调用会被直接拒绝（见 spawn）。第一次给用户开 Codex 组员时说明这两点。
- 额度只在本机读取，不联网、不上传。crew 的脚本自己不发网络请求，也没有把代码或对话发到本机之外的功能。
- 通讯录、交接卡和导出的对话存在 `~/.config/crew/`，只在本机。
- 读取和写入了哪些文件、`allowed-tools` 的作用见 `references/privacy.md`。
