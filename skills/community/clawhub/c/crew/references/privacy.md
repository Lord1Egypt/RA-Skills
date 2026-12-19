# crew：权限与隐私

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

## 权限与隐私

- **Codex 组员默认 full access**（`-s danger-full-access -a never`）：不受沙箱限制、不请求审批，范围是整台机器。这是组员能通过 tmux 主动发消息的前提；不需要时用 `--sandbox`。第一次给用户开 Codex 组员时说明这一点。
- **额度只在本机读取**，不联网、不上传：
  - Codex：读 `~/.codex/sessions/` 下最近的会话记录里的 `rate_limits` 事件；
  - Claude Code：读 `~/.claude.json` 里 `/usage` 的缓存（只用 `cachedUsageUtilization` 和账户 ID 做匹配）；缓存超过 10 分钟时，在隐藏终端里启动一次 `claude -- /usage`（关闭 hooks、MCP 和工具，不发送对话）刷新；
  - agy：在隐藏终端里启动一次 `agy`，用 `--settings` 临时注入状态栏命令（指向本 skill 的 `advise.py`），读取它交给状态栏的额度数据，不发送对话；
  - 两个探测都在 crew 自己的空目录 `~/.cache/crew/probe` 里运行，首次会自动确认"信任此文件夹"。
  - `CREW_NO_QUOTA=1` 关闭以上全部读取。
- **来自别处的组文件会被拒绝**：读 `.crew.json` 时检查成员名称、agent、模型、effort、会话名、会话 ID、`mcp_approve`、组名和组 ID，有一项不是 crew 写出的格式就停下并指出是哪一项。交接卡和对话备份只从本项目的 `.crew/` 和通讯录目录（`~/.config/crew/`）里取。这样克隆来的仓库自带的 `.crew.json` 不能让 crew 删到、拷到别处的文件，也不能给 agent 的启动命令加参数。crew 在项目里的文件（`.crew.json`、`.crew/` 里的一切、`*-crew.command`）有一个是符号链接时同样停下：crew 自己不创建符号链接。快照仓库 `.crew/snap.git` 只在它是 crew 建的样子时才用（设置和文件都是 crew 自己写的，没有 hooks），否则不拍快照并说明原因，删掉它会重建。仍要注意：在不信任的仓库里恢复别人留下的组，成员会在那个目录里启动，Codex 成员默认是 full access。
- **不联网**：crew 的脚本自己不发网络请求，也没有把代码或对话发到本机之外的功能。联网的只有各 CLI 自己。
- **review** 会读取被审对话在本机的记录（`~/.claude/projects/`、`~/.codex/sessions/`、`~/.gemini/antigravity-cli/brain/`），导出到项目内的 `.crew/review/`，不上传。
- 写入的文件：项目内 `.crew.json`、`.crew/`（含消息记录 `messages.jsonl`，只记每条消息的第一行；main 的收件箱 `inbox/main.jsonl`，存消息全文）、`<组名>-crew.command`；项目是 git 仓库时在 `.git/info/exclude` 末尾加三行忽略规则；用户目录 `~/.config/crew/`（偏好、通讯录）和 `~/.cache/crew/`（额度缓存）。
- **wait / changes** 读取成员的对话记录（同上三处），判断一轮是否结束并取最后一条消息；在 `.crew/snap.git` 保存项目文本文件的副本用于比较，不含二进制、超过 1 MB 的和像凭据的文件（按文件名判断）。都只在本机。
- **通讯录**（`roster`、`card`、`retire`、`rehire`）：`~/.config/crew/roster.json` 记每个组的目录、成员的 CLI、模型、会话 ID 和职责；`~/.config/crew/roster/` 存交接卡和成员离开时导出的对话（Markdown，内容和 `review` 导出的一样，可能含对话里出现过的任何东西）；都只在本机，不上传。`rehire` 会把交接卡和归档复制进项目的 `.crew/`。`roster --forget` 把记录、卡和归档移进 `~/.config/crew/trash/`，30 天后清除；`remove --forget` 直接删除。
- **cmux**：只和本机的 cmux 应用通讯（分屏、侧栏、通知、agent 消息），并读取 cmux 记录的 agent 状态（`cmux sessions`）。成员启动时，窗格的 cmux 变量经一个仅本人可读的临时文件传入，读完即删。成员不带 cmux Computer Use，审阅者不接入 cmux，见 `references/cmux.md`。
- Claude Code 里，frontmatter 的 `allowed-tools` 让本 skill 的脚本命令不必逐次确认；Codex、agy 按各自的权限设置处理。
