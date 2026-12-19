# crew：保存、恢复与已知限制

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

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
- 否则新开一个 iTerm2 窗口（cmux 里是一个 workspace），main 在 `<组名>-main` 里按会话 ID 恢复，其余成员按保存的分屏顺序依次恢复，各自带上原来的模型和 effort。
- tmux 会话还活着（只是窗口关了）时直接接回去，不会重启 agent。
- 恢复到哪个终端：在 cmux 里运行就是 cmux，否则是上次 `save` 时所在的终端；`restore --terminal cmux|iterm2` 可以指定。细节见 `references/cmux.md`。
- **main 的原窗口还开着时会拒绝恢复**：同一个对话不能被两个进程同时写。所以不要在 main 自己的会话里替用户执行 restore；告诉用户先退出当前这个窗口，再双击 `.command`。
- `restore --force` 跳过这项检查。只在用户确认那个进程已经不用（例如卡死的窗口）并明确要求时才加，否则同一个对话会被两个进程同时写坏。

## 已知限制

- 只恢复分屏结构，不恢复窗格的精确尺寸。
- 成员刚 `/clear` 还没说过话就保存，记录的是一个空对话的 ID，恢复时可能找不到对话；让它先回一句话再保存。
- Codex（0.171 起）的命令由后台守护进程执行，脚本靠 `CODEX_THREAD_ID` 和启动时注入的 `CREW_MEMBER` 标记识别调用方。Codex 组员执行 `/clear` 后，新的会话 ID 要等它下一次用 `send` 发消息时才会记录；保存前让它给任意组员发一条消息。
- main 是 Codex 且不在 tmux 里时，它的窗口是按工作目录和启动时间推断的；同一目录开着多个不属于本组的 Codex 窗口时可能分屏到错的窗口，用 `whoami` 核对 `tty`。
- 一个组只有一个 main。脚本从当前目录向上找最近的 `.crew.json`，所以在已有组的目录或其子目录里，另一个不属于该组的会话会被识别为 `guest`（`whoami` 可见）：它不能 `spawn` 或 `save`（可以 `review` 自己的对话）。要在子目录另建一个独立的组，用 `spawn --here`。
- 重启电脑后所有成员的 tmux 会话都不在了，`board` 会把它们全部显示为离线：这时先 `restore`，不要 `remove`。
