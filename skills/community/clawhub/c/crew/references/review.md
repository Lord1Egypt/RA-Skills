# crew：review 审阅对话

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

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
- 只读方式（返回的 `readonly`）：Codex 用 read-only 沙箱，写文件和联网的命令会被拦，并关闭全部 MCP 服务器、插件和 apps；Claude 用 plan 模式，禁用 Edit / Write / NotebookEdit 和 ExitPlanMode，并且不加载任何 MCP 服务器；agy 用 plan 模式（agy 没有按会话关闭 MCP 的办法，它的 MCP 工具仍在）。审阅者执行 `send` 会被拒绝。
- 为什么要关 MCP：只读沙箱和 plan 模式只管命令和文件，管不到 MCP 工具；某个工具在配置里设成免批准时，审阅者也能直接调用它（例如开云 GPU 实例）。
- 启动后告诉用户审阅者的名称、模型和 effort、只读方式。然后**照常继续原来的工作，不要等它，也不要去读它的窗格再据此改口**：采不采纳由用户决定。用户让你看审阅意见时，再用 `read --name <审阅者>`。
- 用户想让审阅者看后来的进展，直接在审阅者窗格里说"看一下新进展"，它知道怎么读取新增的轮次。
- 不再需要时，由 main 运行 `python3 $CREW remove <审阅者>`：关掉它的会话，并把它从组里删掉。
- 不在组里的会话（`guest`）也能审阅自己的对话，审阅者以 `review-<CLI 名>` 加入该目录的组。

`python3 $CREW transcript [--of <成员> | --agent <cli> --session-id <ID>] [--from N] [--tool-chars N]`：把一段对话按同样的格式打印到标准输出（不写任何文件），默认是调用者自己的对话。

### 限制

- 导出里每条工具输出超过 1500 字只留开头和结尾，思考过程不导出（Codex 的推理是加密的，本来就读不到）。需要全文时读原始记录，导出文件开头写了路径。
- 被审 agent 执行 `/clear` 或换了对话后，审阅者看的仍是原来那段；要审新对话就重开一个审阅者。
- agy 的记录里没有工作目录，脚本从它的 tmux 窗格或进程读取，都读不到时用组目录（返回的 `cwd_from` 说明来源）。
- Claude 审阅者：Edit / Write 是禁用的；Bash 里的写命令靠 plan 模式挡，测试中都是模型自己拒绝，权限层一定会拦截这点没有验证。
- 导出文件包含整段对话和工具输出，放在项目的 `.crew/` 下；项目用 git 时把 `.crew/` 加进 `.gitignore`。
