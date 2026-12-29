# 本地命令手册

在 Skill 目录用 Python 3.10+（无第三方依赖）。以下 PowerShell 函数仅简写命令，目录自行选择可信且不被同步的位置。项目状态不能放在源代码或公开包内。

~~~powershell
$state = Join-Path (Get-Location).Drive.Root 'AgentCrew-local-demo'
function Invoke-AgentCrewLocal { python -I .\scripts\agentcrew.py --home $state @args }
Invoke-AgentCrewLocal init --mode eco
Invoke-AgentCrewLocal add first "统计清单 [ask]" --json-object --peer mock-peer
Invoke-AgentCrewLocal add second "准备摘要" --after first
Invoke-AgentCrewLocal run
Invoke-AgentCrewLocal show first
~~~

默认 mock 只产生固定测试数据，不会完成真实业务。命令以 JSON 行输出。ID 限小写英文开头，后续可用数字和短横线。

| 命令 | 行为 |
|---|---|
| init --mode eco --budget 0 | 新建独立账本，已存在则拒绝覆盖。eco / standard / deep 的并行上限分别为 1 / 2 / 4，每任务返工上限 1 / 2 / 3，真实启动预算默认为零 |
| add ID "目标" --pool mock mock-peer | 在指定候选中按未结束任务数选负载最小者；可改成 --agent 指定（支持 codex / antigravity / codebuddy / workbuddy / dsh / doubao / muse）。--peer 是独立审查人，--after 指定前置依赖 |
| reassign ID --agent NEW_AGENT --note "原因" | 换工具接力：当原工具额度耗尽、失败、超时或排队阻塞时，保留原有问答历史、上下文与记忆，切换给同级别另一工具继续执行 |
| run --timeout 600 [--session KEY] [--no-memory] | 默认只处理模拟队列；传 --only ID --live TOOL --exe PATH 执行单次真实启动。--session 维持跨轮次会话摘要，--no-memory 临时关闭记忆自动注入 |
| status / show ID / watch | 快照、单项详细记录、从头回放并跟踪事件。Ctrl+C 退出观察 |
| answer ID 序号 "答复" | 对应 show 最后一条 waiting 事件的 seq。答复后重新排队等待 run |
| send 来源ID 目标ID "消息" | 向排队或等答任务附加上下文，下一轮自动传入 |
| review ID / approve ID 哈希 "依据" / reject ID "说明" | 发起独立互审、核对哈希批准验收（同时自动沉淀成果与返工避坑记忆）、打回返工 |
| cancel ID / recover ID --checked | 请求终止任务，或在确认旧进程退出后将中断任务标为 interrupted |

## 0.5.0 本地记忆沉淀（0 Token）

任务在 `approve`（含 `auto` 自动验收通过）时，脚本会自动把「任务目标 + 验收依据 + 产出摘要」沉淀为 `artifact` 记忆；若经历过 `reject` 返工，还会自动提炼一条 `pitfall` 避坑记忆。下次派工时自动按置顶与相关性限量（`≤1200` 字）注入提示词。支持 `--global` 操作跨项目全局记忆库（`~/.agentcrew/memory.sqlite`）。

~~~powershell
Invoke-AgentCrewLocal memory add "桌卡两字姓名中间保留两个半角空格" --kind rule --topic "排版规范" --pin
Invoke-AgentCrewLocal memory search "桌卡"
Invoke-AgentCrewLocal memory list --kind pitfall
Invoke-AgentCrewLocal memory pin 1 --unpin
Invoke-AgentCrewLocal memory archive 1
Invoke-AgentCrewLocal memory export --out .\MEMORY.md
~~~

- 记忆类型（`--kind`）：`rule`（约束规范）、`decision`（架构决策）、`pitfall`（避坑教训）、`artifact`（验收成果）、`fact`（项目事实）。
- `run` 或 `auto` 可加 `--global-memory` 同时检索项目账本与全局记忆库，或加 `--no-memory` 关闭本轮注入。

## 0.5.0 跨对话聊天与会话续接

不同聊天窗口、不同主管会话（如从 Codex 切换到反重力或 WorkBuddy）可通过 SQLite 共享聊天总线跨对话留话、交接上下文。发往 `#handoff` 频道、指定 `--to AGENT` 或绑定 `--task ID` 的消息会在对应任务下一轮执行时自动带入。

~~~powershell
Invoke-AgentCrewLocal chat post "Codex 额度见底，后续测试转交反重力与 CodeBuddy" --channel handoff --from codex-supervisor
Invoke-AgentCrewLocal chat post "注意核对导出字段" --channel general --from supervisor --to antigravity --task fix
Invoke-AgentCrewLocal chat read --channel handoff --since 0
Invoke-AgentCrewLocal chat channels
~~~

- 连续会话：在 `run` 时传入 `--session SESSION_KEY`（如 `--session release-05`），账本会自动记录并续接跨轮次、跨工具的阶段执行摘要。

## 豆包与 Muse 通用后台 CDP 接入

面向所有新安装用户采用免 Node、免第三方库、免开放 TCP 端口的 Chromium 原生管道（`--remote-debugging-pipe` + Edge/Chrome `--headless=new`），穿透本机防火墙回环限制，且绝不复制系统浏览器或客户端凭据：

~~~powershell
# 1. 首次使用弹出独立配置窗口手动登录一次，登录完成后关闭该窗口
Invoke-AgentCrewLocal cdp-login doubao
Invoke-AgentCrewLocal cdp-login muse

# 2. 后续在后台无界面静默派工（需已开启预算并确认免费/套餐保障）
$Browser = (Invoke-AgentCrewLocal discover | ConvertFrom-Json).doubao.path
Invoke-AgentCrewLocal budget --total 10 --daily 5 --per-task 3
Invoke-AgentCrewLocal add draft "整理三点更新摘要" --agent doubao
Invoke-AgentCrewLocal run --only draft --live doubao --exe $Browser --confirm-included
~~~

- WorkBuddy 与 CodeBuddy 共用本机 `codebuddy` CLI 免费通道（仅当 `hy4flash-free` 仍在清单中才允许免费请求，执行后核对费用回执。成员模式见[单任务授权](members.md)），可直接用 `--agent workbuddy` 或 `--agent codebuddy` 调度。

## 账本额度、探测选模与安全网页看板

- **多维预算**：`budget --total 100 --daily 20 --per-task 4` 或 `budget --task ID --cap 2`；`0` 为暂停，`-1` 为解除该层限制，默认累计预算为 `0`。
- **选模与超时**：`models TOOL` 查看候选，`config TOOL --model ... --easy-model ... --hard-model ... --timeout 600 --idle-timeout 0` 配置默认策略。
- **自动额度守卫**：Codex 与反重力逐次自动检查，不需 `--confirm-included`。Codex 五小时剩余 ≤7% 暂停普通调用，2%<剩余≤7% 仅经核实的反重力小任务、≤2% 停止全部调用，周≤15%及relay周≤20%保护仍生效；反重力普通调用与自动接力均按看板设置，默认五小时与周预留均为 0%，任一窗口耗尽仍暂停；查询失败自动停止。
- **Codex 工作区写入**：仅 Codex 主任务手动 `run` 支持 `--workspace 绝对路径 --permission workspace|authorized --authorize TASK_ID`；审查与 `auto` 保持只读。
- **安全交互看板**：`dashboard.py --home PATH` 启动本地看板（支持「任务调度 / 跨对话聊天 / 记忆沉淀库 / 接入详情」四页签）。HTTP 模式下可在网页直接回复提问、批准/打回验收、换工具接力、发送跨对话消息及管理记忆；**网页端严禁直接启动真实模型进程**，杜绝误触扣费。防火墙阻断回环端口时自动降级为 `dashboard.html` 文件只读模式。

## 工作流模板

在独立账本先用 team apply video 建立模拟团队，然后执行 flow video reel "短片主题" 预览，追加 --create 建立四个任务。design、dev 同理。已有团队可用 --roles 成员1 成员2 成员3 替换默认角色。第一步验收后，第二和第三步可并行，第四步等待两份验收结果。由主管按原有 run、pair、approve 流程推进，创建模板不会自动消耗额度。

## 自动交叉验收 peer-loop

仅用于单个已绑定作者及审查成员的任务。默认离线。用 add 的 --member 和 --peer-member 分别指定两个独立成员，使用 peer-loop ID --must 必填文字，可多次指定 --must。默认最多启动四次、返工一次。收到提问、超时、工具故障或预算不足时暂停，不会自动换模型。

真实模式支持 Codex、反重力和 WorkBuddy 允许清单中的项目型号。只有用户明确授权积分、工具和调用次数后才可追加 --live --points-reviews 2。次数是审查调用上限，不是积分金额。项目总预算仍然生效。模型评价通过后，脚本再检查文件哈希及必填内容。事实核查和对外发布需另行确认。


## 共享 Skill 与通用工作台

引用已有本机共享技能根：`skills add-root PATH --scope shared`；已有共享中心目录表：`skills add-catalog PATH\catalog.tsv`；`skills catalogs` / `skills scan` / `skills list` 查看与刷新，`skills assign MEMBER SKILL...` 按确认分配。相同内容去重，共享重名不同内容报告冲突，不静默选版本。禁止擅自下载/安装或执行技能。

通用工作台使用 [预览与确认创建说明](workbench-preview.md)：`workbench-preview SPEC.json` 为只读；显式批准准确草案后，`workbench-create SPEC.json --confirm HASH` 将确认的新成员及待办原子写入同一账本。未启动模型。原看板任务页同样提供预览与确认创建。
