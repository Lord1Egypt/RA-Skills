# crew：通讯录、交接卡、退役与重新上岗

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

## 通讯录记什么、放在哪

通讯录记这台机器上 crew 开过的每个组和每个成员，包括已经离开的。它放在项目之外：

| 位置 | 内容 |
|---|---|
| `~/.config/crew/roster.json` | 记录本身：每个组的目录、现有成员、已离开的成员 |
| `~/.config/crew/roster/<组 id>/<成员>/` | 成员留下的东西：`card.md`（交接卡，旧版本带时间戳留在旁边）、`conversation-<会话 ID 前 8 位>.md`（导出的对话） |
| `~/.config/crew/trash/` | 从通讯录删除的成员和它留下的东西，保留 30 天 |

项目里的 `.crew.json` 仍然是现有成员的依据；它每次变动（开成员、移除、保存、改职责……）通讯录跟着更新，不用手动登记。`.crew.json` 里多了两项：`id`（组在通讯录里的编号，目录改名或移动后凭它认回同一个组；整个目录被复制时副本会得到新编号）和 `retired`（已离开的成员）。通讯录读不了或写不了时，其他命令照常工作。

## roster：查看

```bash
python3 $CREW roster --text            # Markdown 表格，每组一张，转述给用户用这个
python3 $CREW roster                   # JSON
python3 $CREW roster --scan ~/Documents ~/Desktop   # 把这些目录下已有的组补登记进来（不改项目里的文件）
python3 $CREW roster --archive         # 把通讯录里所有还在 CLI 里的对话导出一份备份
python3 $CREW roster --forget <组>             # 从通讯录删掉一个组（组名、id 或目录）
python3 $CREW roster --forget <组>/<成员>      # 只删一个成员
python3 $CREW roster --restore <删除时返回的 id>   # 撤销一次删除
```

- 每个成员一行：职责、CLI · 模型、状态、对话记录、有没有交接卡。
- **状态**：`在线`（tmux 会话开着，或 main 的进程还在）、`离线`、`已退役` / `已移除`（离开的方式）、`历史补登`。
- **对话记录**：`在 CLI 里`（原始记录还在，可以 `restore` 或 `review`；带“已备份”表示通讯录里另有一份导出）、`已归档`（只剩导出的那份，在 `~/.config/crew/roster/<组 id>/<成员>/` 下）、`没有了`（CLI 已经删掉，也没有导出）、`未记录`（没有会话 ID）。
- **各 CLI 会自己删旧对话**：Claude Code 默认只留 30 天（`cleanupPeriodDays`），Codex 也会清理。`roster --archive` 把还在的都导出到 `~/.config/crew/roster/`，已经导出且没有更新的跳过；返回的 `archived` 里是新导出的、已是最新的、原始记录已不在的各有多少。用户提到怕对话丢、或某个组很久没动时运行它。
- `历史补登` 的成员是从旧对话里找回来的（组文件里已经没有它，或整个目录都不在了），日期是它最后一次有记录的时间。

## 从通讯录删除

`roster --forget <组>` 删掉一个组，`roster --forget <组>/<成员>` 只删一个成员：

- **只动通讯录，不动项目**。项目的 `.crew.json`、对话、tmux 会话都不变；要让成员真正离开一个组，用 `retire` 或 `remove`。
- 删除的成员从通讯录消失，它的交接卡和对话备份移进回收站（`~/.config/crew/trash/`），保留 30 天。期间可以恢复：`roster --restore <id>`（`roster` 的 JSON 里 `trash` 列出可恢复的）。
- **在线的成员删不掉**，整组删除时它们会留下（返回的 `still_running`）。
- 项目里还登记着的成员，删除后只是不再显示：它如果又运行起来，或者同名成员换了新对话，会重新出现。只存在于通讯录里的（历史补登的）则直接去掉。
- 用户说“把通讯录清一下”“这些不要了”时，先用 `roster --text` 列出来，确认要删哪些，再逐个 `--forget`。

## role：职责

一句话说明成员负责什么，显示在通讯录里，方便以后找到“当时谁负责这个”。

```bash
python3 $CREW spawn --name server --role "后端接口和部署" ...
python3 $CREW role "后端接口和部署"            # 写自己的
python3 $CREW role --for server "后端接口和部署"   # main 替别人写
python3 $CREW role                             # 查看
```

没写职责的成员，登记交接卡时会用卡里“职责”那一行补上。

## card：交接卡

交接卡是成员自己写给接手者的一页纸：职责、已定的结论（每条带原因和依据）、当前进度、关键文件、未决问题、踩过的坑。它由成员在还记得来龙去脉时写，接手的新成员只读这张卡，不带旧对话，所以上下文很轻。

```bash
python3 $CREW card                 # 成员自己：返回该写到哪里、按什么结构写
python3 $CREW card --check         # 成员自己写完后：检查并登记
python3 $CREW card design          # main：让 design 现在写，等它写完，检查并登记
python3 $CREW card design --check  # main：它已经写好了，只检查并登记
```

- 卡写在项目里的 `.crew/cards/<成员>.md`，登记时复制一份到通讯录。
- 检查只看结构：五个小节都在、模板里的提示语已换掉、正文不少于 200 字。**内容对不对脚本判断不了**，重要的角色让 main 读一遍，或开一个 `review` 对着原对话查。
- `card <成员>` 返回的 `status`：`ready`（已登记）、`not_written`（它这一轮结束了但没写卡，用 `read` 看它说了什么）、`invalid`（`problems` 里是缺什么，用 `send` 让它补，再 `card <成员> --check`）、`pending`（还没写完）、`closed`（会话关了）。
- **这条命令最长等 `--minutes` 分钟（默认 6）**。Claude Code 里给 Bash 调用设 `timeout: 400000`，或放后台运行。被超时打断没关系：再运行一次会接着等，不会让它重写（`via: "asked_before"`）。
- 只读审阅者和不在 tmux 里的成员写不了卡。
- 长时间工作的成员，可以在一个阶段结束时让它更新一次卡，不必等到退役。

## retire：退役

```bash
python3 $CREW retire design            # main 专用
python3 $CREW retire design --no-card  # 不要交接卡
```

依次做四件事：让成员写交接卡（它最近一轮刚写过、之后没接新活就不再要求）→ 导出它的对话存进通讯录 → 关掉 tmux 会话 → 把它的记录从 `members` 移到 `retired`。它的任务登记和排队中的消息同时清掉。

- **没拿到可用的交接卡时不会退役**：返回 `retired: null` 和 `card_status`，成员还在。处理好再运行一次，或者用户明确不要卡时加 `--no-card`。
- 等卡的时间和超时处理与 `card <成员>` 相同（`--minutes`，默认 6）。
- 只读审阅者、不在 tmux 里的成员写不了卡，直接退役，`card_note` 里说明原因。
- main 不能退役。用户想换一个上下文更轻的 main：main 运行 `card` 写好自己的卡并 `card --check`，用户在项目目录新开一个会话，让它先读 `.crew/cards/main.md`。
- 退役前告诉用户要让谁退役。成员手上的活没做完时，先问用户是等它做完还是现在就交接。

## remove 和 retire 的区别

| | 交接卡 | 对话归档 | 记录 |
|---|---|---|---|
| `retire <成员>` | 让它写 | 有 | 留在 `retired`，状态 `已退役` |
| `remove <成员>` | 不要求（已有的保留） | 有 | 留在 `retired`，状态 `已移除` |
| `remove <成员> --forget` | 删掉 | 删掉 | 不留 |

对话归档只在 CLI 还留着原始记录时做得成；做不成时 `archive` 为空，其余照常。`remove <已离开的成员> --forget` 删掉它留下的记录、卡和归档，不经过回收站。

## rehire：让新成员接手

```bash
python3 $CREW rehire design                                  # CLI、模型、effort、职责都照旧
python3 $CREW rehire design --agent claude --model claude-opus-5-5 --effort high   # 换一个 CLI，这时必须给 --model
```

- 开的是一个**新对话**：同一个名称、同一个 tmux 会话名，旧对话不恢复。它的说明消息里带着交接卡的位置（复制到项目里的 `.crew/cards/<成员>.md`）和完整对话归档的位置（`.crew/archive/<成员>.md`，告诉它只搜不通读），并要求它读完卡后用一两句话说出自己理解的职责和下一步，先不动手。
- **把它的回复转述给用户核对**，对了再交办。卡里的结论它会按依据核实，文件可能已经变了。
- 其余参数和 `spawn` 相同：`--from`、`--split`、`--sandbox`、`--mcp-approve`、`--role`、`--main-model`、`--main-effort`、`--here`。同一个 CLI 时，Codex 的 `--sandbox` 和 `--mcp-approve` 沿用原来的。
- 之前的任职记录留在成员的 `previous` 里（CLI、模型、会话 ID、离开时间、归档位置）。
- 没留交接卡的成员也能 `rehire`，说明消息里会写明没有卡，只有归档可查。
- 审阅者不用 `rehire`，重新运行 `review`。
- `spawn` 用一个已离开成员的名称会被拒绝，并提示改用 `rehire`、换名称，或先 `remove <名称> --forget`。

想接着旧对话做（而不是从交接卡重新开始），成员还在组里时用 `restore`；已经离开的成员只能 `rehire`。

## 限制

- 只登记这台机器上的组。别的机器、服务器上的 agent 不在里面。
- 通讯录不是消息通道：给成员发消息仍然要它在线（`send`），或先 `rehire`。
- 归档是导出的 Markdown，工具输出只留首尾；原始记录由各 CLI 保管，CLI 删掉后只剩归档。
- 交接卡的质量取决于写它的模型，脚本只检查结构。
