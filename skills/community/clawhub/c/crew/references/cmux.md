# crew：在 cmux 里

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

crew 按窗格所在的终端自动选择：窗格在 cmux 里就用 cmux 分屏，在 iTerm2 里就用 AppleScript。命令、`.crew.json`、tmux 会话都一样，同一个组可以先在 iTerm2 用、再到 cmux 恢复。`whoami` 的 `terminal` 字段显示当前在哪个终端。

## cmux 里多出来的能力

| 能力 | 说明 |
|---|---|
| 侧栏 | 有登记任务的成员显示一条「名称：当前任务」，`flow` 显示为进度条。内容只来自 `task` 和 `flow`，跑这两个命令或 `board` 时更新 |
| 通知 | `flow --status N blocked` 弹系统通知；抄送给 main 的消息进收件箱时在 main 的窗格上标一下，不弹通知 |
| 给 main 发消息 | main 是 Claude 且不在 tmux 里时，`send --to main` 经 cmux 立即送达（`via: "cmux"`），不用等它查收件箱。`--cc main` 仍进收件箱，免得每句抄送都唤醒它 |
| 给 Claude 成员发消息 | 输入框被占用（有草稿、正在等审批）时改由 cmux 送达，不碰输入框；审批框开着时等用户处理完才送达 |
| 成员状态 | `board` 和 `watch` 在屏幕内容不足以判断时，参考 cmux 记录的状态 |
| cmux 重启 | 成员的 tmux 会话不受影响，cmux 重新打开时自己把窗格接回去；电脑重启后会话没了，用 `restore` |
| Codex 当 main | 可以直接分屏，不需要先在 tmux 里启动（iTerm2 里需要） |

经 cmux 送达的消息，cmux 会向收件方注明“不是操作者的指令”。crew 在开场说明里告诉 Claude 成员这是组员消息；收件方仍可能先确认再动手，重要的任务看它有没有真的开始做。

## 状态怎么判断

以屏幕为准，cmux 的记录只作补充，因为它单独用不准：按 Esc 中断后仍显示 `running`；审批框弹出几秒后才变成 `needsInput`。`board` 里的「等你处理」表示窗格里有选择框在等用户；main 不在 tmux 时没有屏幕可读，显示「在线」。

## 恢复

- 在 cmux 里运行 `restore`，恢复到 cmux（新开一个 workspace）；在别处运行，恢复到上次 `save` 时所在的终端。`--terminal cmux|iterm2` 可以指定。
- cmux 只接受自己窗格里的进程。双击 `<组名>-crew.command` 时它多半在“终端”或 iTerm2 里运行，这时脚本会让 cmux 重新打开这个文件，在里面完成恢复，然后关掉那个临时 workspace。

## 权限

- cmux 给它启动的每个 agent 附加一个能操作本机应用的 MCP 服务（cmux Computer Use）。crew 的成员**不带**它，凭据也不传；main 保持用户自己的设置。
- 普通成员经 cmux 的包装器启动，以便上报状态。包装器启动 Codex 时带 `--dangerously-bypass-hook-trust`（cmux 里手动开的 Codex 也是这样）：项目里自带的 Codex hooks 不再询问就会运行。
- 只读审阅者不经包装器，也拿不到任何 cmux 变量。

## 出问题时

- “在 cmux 和 iTerm2 里都找不到 tty”：agent 不是从这两个终端的窗格启动的，或 cmux 拒绝了连接。跑 `doctor` 看 `cmux` 一项。
- 成员接到新窗格后（关掉窗口再 `restore`，会话没断），它的 cmux 变量仍是旧窗格的，cmux 消息送不到，自动退回排队方式。
