# 连接 Musey

一份 Skill，供可安装技能并执行脚本的 Agent 使用，例如 WorkBuddy、Codex、Cursor、Claude Code 等。Python 3.10+ 标准库，无额外 pip/npm/MCP 依赖；网络与执行权限遵守宿主设置，不能绕过权限拒绝。

## 首次连接：用户无需复制密钥或敲命令

安装后用户说“连接 Musey”，由 Agent 执行：

```bash
python3 <实际 Skill 路径>/scripts/musey.py status
# 尚未配置或已撤销时：
python3 <实际 Skill 路径>/scripts/musey.py login --name Codex
```

`--name` 用实际宿主名称；不清楚时用“创作助手”，名称不代表宿主身份已验证。使用宿主可用的 Python 启动器（Windows 可用 python/py -3）。用发现的绝对路径，不依赖当前工作目录。

login 输出 verification_uri 和连接码，并尽可能自动打开浏览器。用户登录 Musey、核对连接码、点一次“同意连接”，脚本就会自动保存本机配置。Agent 可将公开连接链接给用户，但不要求用户打开终端粘贴 Key。默认最多轮询约 30 秒，另加单次网络调用超时；也可用 `--wait-seconds 0` 只轮询一次。暂未确认返回 `authorization_pending`，原请求保存于凭据文件旁的私有 `.login.json`，其中设备码不可回显、上传或读入对话。

原进程仍在运行时继续等原进程；已返回 pending 后，用户说确认完成再重跑相同 login，会恢复原设备请求，不重复创建连接。不要把 pending 当作已连接，停止 get_capabilities、validate_plan、报价、生成和账号查询等鉴权调用。过期返回 `authorization_expired`，拒绝返回 `authorization_denied`；均不自动重建，只有用户明确要求重新连接才使用 `login --restart`。不循环重试登录。

若浏览器不能在该环境打开，用 `--no-browser`，把脚本输出的公开链接交给用户，确认后仍由原进程保存。云端/远程宿主须明确说明配置保存于该运行环境；不要上传本机密钥到项目或共享工作区。

## 无人值守、审核与未连接时的交付

`--no-browser` 仅禁止自动打开浏览器，不会跳过账号授权。无人确认时不要运行登录流程或重复调用被鉴权拦截的工具。宿主若已通过私密环境变量注入 `MUSEY_API_KEY`（服务地址用 `MUSEY_API_URL`），直接沿用，Agent 不读取或打印其值；否则先交付完整歌词和 plan，运行不读凭据、不联网的本地预检：

```bash
python3 <script> check-plan --json-file /工作区/plan-arguments.json
```

参数仍为 `{"plan":{...}}`。输出明确标注 `validation_scope=local_preflight` 与 `server_validation_required=true`，只检查已知 v2 静态格式和部分约束，不代表账号有模型权限、服务器校验通过或余额充足。连接后必须继续 get_capabilities 与真实 validate_plan。没有 Key 时不能核实上次任务是否完成、是否扣费或剩余次数；说明缺少哪项事实证据，不将未知说成失败、未扣费或零次数。已有用户导出的任务回执可辅助整理，但不得冒充最新账号查询。

平台审核若要实测生成与核账，须通过平台非公开的审核凭据机制提供专用测试账号和限定额度；公开包不包含测试 Key、共享账号或匿名真实消费入口。当前客户端没有模拟生成、模拟账本或伪造音频通道。

从 Musey 页面下载的 Skill 自带公开的服务地址，测试包连接测试站，正式包连接正式站。源码版默认正式站；确有需要可给 login 加 `--issuer https://agent-test.museyai.com`。已有本机配置时默认沿用其地址，不混用正式/测试账号。

## 正常创作

Key 连接后固定自动执行，按账号剩余基础版/专业版次数计费，不另设 Key 每日限额，不逐次打开浏览器。密钥持续有效，用户可在 Musey 的“应用连接”随时断开。只有首次浏览器连接确认权限；报价、校验本身不扣次数。

```bash
python3 <script> call get_capabilities
python3 <script> call validate_plan --json-file /工作区/plan-arguments.json
python3 <script> call quote_operation --json-file /工作区/plan-arguments.json
python3 <script> call create_generation --json-file /工作区/quote-arguments.json
python3 <script> call get_job --json-file /工作区/job-arguments.json
python3 <script> download TRACK_ID --format mp3 --output /用户指定目录/作品.mp3
```

参数是工具对象：`{"plan":{...}}`、`{"quote_id":"原报价ID"}`、`{"operation_id":"原操作ID"}`。不要在参数文件放 Key。详细字段见 [工具契约](tools.md)。用户已明确要求生成且报价 approval_required=false，直接执行，不再次索取消费确认。

同一服务/密钥/quote_id 确定性使用同一幂等键。网络失败保留原报价、操作查询，不换入口或重新报价重建任务。余额不足就给正常额度入口；临时限流尊重返回间隔。401 先提示失效，再按用户意愿重新连接，不自动换账号。下载不覆盖文件，不向音频服务器发送个人 Key。宿主能播放或交付文件就复用，不能理解音频时不假装已试听。

## 手动 Key 备用方式

用户确需手动配置，可在 Musey 的 `/agent/connections` 创建 Key，并由用户本人在终端运行 `python3 <script> configure`，按隐藏提示粘贴；密钥不得发送到聊天。默认保存在 OS 用户目录 `~/.config/musey/credentials.json`（POSIX 0600），不写进 Skill 或项目。可由宿主私有环境注入 MUSEY_API_KEY/MUSEY_API_URL；其优先级高于本机文件，重新连接前应由用户处理无效的环境覆盖。

## 安装

首选把 Musey 页面提供的安装指令发给当前 Agent：读取公开 `/api/agent-skill/install`，下载托管安装器，由 Agent 选择对应宿主目录执行，再查询状态或发起浏览器连接；用户无需操作终端。安装器备份旧 Musey，保留其他技能和凭据，不自动覆盖其他服务环境。WorkBuddy 默认用户技能目录 `~/.workbuddy/skills/`；ZIP 导入作为备用。Codex 可放在 `~/.agents/skills/musey-music/`；Cursor 可放在 `~/.cursor/skills/musey-music/`，Claude Code 可放在 `~/.claude/skills/musey-music/`；其他 Agent 使用其实际技能发现目录。以宿主实际发现与组织权限为准。安装/更新保留其他 Skill 和用户配置。同一台机器、同一 OS 用户的多个宿主可共用已保存配置，无需重复连接；换环境则单独连接。
