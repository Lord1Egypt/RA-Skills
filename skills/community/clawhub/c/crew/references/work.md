# crew：等结果、看改动（wait / changes）

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

`send` 给成员交办一件事时，crew 记下时间和项目文件当时的样子。`wait` 等它有结果，`changes` 看这段时间改了什么。cmux 和 iTerm2 里都一样。

## wait

```bash
python3 $CREW wait                   # 等交办过的成员，任何一个有结果就返回
python3 $CREW wait --all             # 全部有结果才返回
python3 $CREW wait design            # 只等 design；没交办过也能等（等它手上这轮做完）
python3 $CREW wait --minutes 20      # 最多等 20 分钟（默认 60）
python3 $CREW wait --notify          # 立即返回，以后每有结果就给 main 发一条消息
```

**谁用哪种**：

- **Claude**：用后台命令运行 `wait`（Bash 工具的 `run_in_background`），然后结束这一轮。命令退出时 Claude Code 会自动叫醒你。不要在前台等，也不要反复 `read`。
- **Codex、agy 当 main**：用 `wait --notify`，然后结束这一轮。后台进程会把结果作为 `[from crew-wait 时:分]` 消息发来，全部有结果后自动退出。运行期间新交办的事也算在内，重复运行不会重复通知。只有 main 能用。

返回的 `events` 里每项有 `name`、`event`、`asked`（交办的内容）、`said`（它这一轮最后说的话）：

| `event` | 含义 | 怎么办 |
|---|---|---|
| `finished` | 做完了一轮 | 看 `said` 和 `changes`。一轮结束不等于任务完成，它可能是停下来提问 |
| `interrupted` | 用户在它窗格里按了中断 | 问用户，不要自动重发 |
| `error` / `stalled` | 以错误结束 / 断线停住 | `watch --nudge` 让它继续 |
| `needs_user` | 窗格里有审批或选择框 | 告诉用户去处理，不要替他选；再运行 `wait` 继续等，同一个框不会重复报告 |
| `idle` | 空闲了一分钟，没看到它处理这条消息 | `read` 看窗格 |
| `closed` | 会话已关闭 | 告诉用户 |
| `mail` | main 的收件箱有新消息（只对 main） | `inbox --text` |

- 除了 `finished` 和 `idle`，其他情况即使加了 `--all` 也会立即返回。`waiting_for` 是还没有结果的成员，处理完后再运行一次 `wait`。
- 是否做完，看屏幕加上对话记录里的“这一轮结束”标记，并且要晚于交办时间；还有消息在排队时不算做完。
- 成员启动了后台任务后结束这一轮，也会报 `finished`，看 `said` 里它怎么说。

## changes

```bash
python3 $CREW changes design          # 改了哪些文件，diff 存到 .crew/changes/design.patch
python3 $CREW changes design --text   # 直接输出 diff
python3 $CREW changes design --open   # 在它旁边打开给用户看：cmux 用图形视图，iTerm2 用 less
python3 $CREW changes design --now    # 和现在的文件比，而不是和它交活时比
```

- **起点**是交办的那一刻；它还在忙的时候追加的消息不会重置起点。**终点**是 `wait` 报告它有结果的时候；没用过 `wait` 就是现在。
- 比的是整个项目目录：所有人共用一个目录，同一时间其他成员、你或用户改的也会在里面。`also_working` 列出同期在干活的成员；要分清是谁改的，问对方或看它的 `said`。
- 项目不是 git 仓库也能用。成员自己提交过也不影响，比的是文件内容。
- `changed_without_diff` 是变过、但不保存内容的文件：图片音视频等二进制、超过 1 MB 的、像凭据的（`.env`、`*.pem` 等），以及超出上限的（内容最多存 6000 个文件、60 MB，文件少的目录优先）。
- 直接在成员窗格里说的活没有起点，`changes` 会报错。

快照存在 `<项目>/.crew/snap.git`，是 crew 自己的仓库，不碰项目的 git。里面有项目文本文件的副本；不要了可以直接删，下次交办会重建。大目录第一次会慢几秒。
