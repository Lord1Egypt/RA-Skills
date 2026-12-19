# crew：消息投递与点对点

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

## 投递方式：不打断用户正在输入的内容

用户可能正在某个窗格的输入框里打字。`send`（以及 `watch --nudge` 发出的消息）按收件方选择投递方式，返回的 `via` 字段说明实际走了哪条：

| 收件方 | 方式 | `via` |
|---|---|---|
| Codex | `codex queue` 放进对方当前对话的队列，不碰输入框；空闲时立即处理，忙时这一轮做完再处理 | `codex-queue` |
| agy | `agy agentapi send-message` 直接送进对话，不碰输入框；agy 窗格不显示收到的原文，crew 在该窗格的 tmux 状态栏提示一行 | `agentapi` |
| Claude，以及上面两种方式不可用时 | 只在对方输入框为空、且 8 秒内没人在该窗格按键时才打字提交 | `typed` |
| Claude 成员在 cmux 里，而输入框被占用；或不在 tmux 里的 Claude main | 经 cmux 的 agent 消息送达，不碰输入框（见 `references/cmux.md`） | `cmux` |

- 输入框有内容或有人在打字时返回 `via: "queued"`：消息存进 `<项目>/.crew/outbox/<成员>/`，后台进程每 2 秒检查一次，空出来就按顺序发出，对方窗格的状态栏会提示有消息在等。30 分钟仍发不出就移到 `outbox/<成员>/expired/`。不需要重发。
- `via: "left_in_box"`：粘贴的瞬间用户刚好开始打字，消息留在输入框里没按回车，由用户决定发不发。
- agy 的通道要先登记：agy 成员每次运行任何 crew 命令时，脚本自动记下它的会话地址（`~/.cache/crew/agy/`，仅本人可读）。新开时的说明消息会让它先运行一次 `whoami`；恢复后地址会变，`restore` 会提示它重新登记。登记前或地址失效时自动改用打字方式。
- `doctor` 会检查 `codex queue` 和 `agy agentapi` 在本机能否使用。

## 点对点：组员之间直接联系，也可以跨组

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
