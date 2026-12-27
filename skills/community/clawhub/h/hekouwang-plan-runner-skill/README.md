# 会勇禾口王·项目规划执行流程管家

把需要跨会话推进的项目想法、方案、阶段计划、执行进度和复盘，整理为可追踪的本地过程文件。它管理的是「过程」，不替代 PRD、技术方案、上线文档或其他正式交付物。

当前版本：`0.6.2`。许可：[MIT-0](LICENSE.md)。版本变更见 [`CHANGELOG.md`](CHANGELOG.md)。

## 何时使用

适合：

- 记录可能流失的产品或项目想法；
- 把较复杂想法拆成可执行计划；
- 把候选改进项整理成审核看板，由用户逐个批准、否决或暂缓后再执行（逐项审核模式）；
- 评审想法池里的原始想法（实现可行性、优缺点与方案取舍），整理成逐项审核 Plan 并回链想法池；
- 为已确认的 Plan 生成可移植的 Agent 执行 Prompt；
- 通过主 Agent 和多个子代理并行落地独立任务；
- 跨会话继续推进同一事项；
- 按节点验证、暂停确认、复盘归档。

不适合：

- 单次简单问答；
- 一行代码小修；
- 仅撰写正式 PRD 或上线文档；
- 没有项目载体的泛泛待办。

## 安装

将本仓库软链到宿主 Agent 的 Skill 目录。以 CodeBuddy 为例：

```bash
mkdir -p ~/.codebuddy/skills
ln -s /path/to/hekouwang-plan-runner-skill ~/.codebuddy/skills/hekouwang-plan-runner-skill
```

Claude Code 可将软链放到 `~/.claude/skills/`。安装后直接对 Agent 说：

- 「记个产品想法：……」
- 「评审想法池，整理成新 Plan，我逐个审核。」
- 「把这个想法做成落地计划。」
- 「生成 Agent 执行 Prompt。」
- 「继续做这个项目。」
- 「复盘这个项目。」

完整触发描述与运行规则见 [`SKILL.md`](SKILL.md)。

## 流程速览

五个阶段：

1. **想法**：记录背景、目标用户和价值假设。
2. **方案**：澄清需求，比较候选方案，明确不做什么。
3. **落地规划**：拆成 3–7 个阶段，写清完成标准、涉及范围和验证方式。
4. **执行安排**：按阶段推进，验证通过后才打勾。
5. **结果复盘**：记录偏差、验收结果、经验去向和派生想法。

规模分级：

- **S 小事**：不建过程文件，直接做。
- **M 功能**：一个完整功能，建立一份过程文件。
- **L 项目**：多个里程碑，每个里程碑一份过程文件，并用 `OVERVIEW.md` 汇总状态、实际日期、时间甘特图和链接。

## Agent 执行 Prompt

规划确认后，对 Agent 说「生成 Agent 执行 Prompt」。Skill 会把一份可直接复制的 Prompt 写入过程文件的 `Agent 执行 Prompt` 区块，并在回复中完整输出；这个动作不会自动启动实现。

Prompt 包含执行授权、必读上下文、任务契约、文件边界、共同约束、集成验收和结果回报格式。存在多个独立任务时，默认采用主 Agent + 多子代理并行：主 Agent 可直接调度子代理，子任务同时启动，共享文件和最终集成由主 Agent 负责；宿主不支持子代理时按依赖顺序串行执行。

Plan 的范围、依赖或验收标准变化后应整段重新生成 Prompt（不局部手改片段），并运行脚本刷新契约哈希。执行结果回写 `- 验证记录` 和任务状态，不改写原始 Prompt 快照。

## 逐项审核模式与状态单源

当用户说「整理进 Plan，我逐个审核」时，使用 `SKILL.md` 4.4 的逐项审核模板：

- 状态只存放在唯一一张「任务与审核总表」里，取值限 `待审核 / 已批准 / 修改后再审 / 暂缓 / 已否决 / 已完成`（纯枚举，不加括号补丁）；详情小节不再重复写状态行。
- 总表「审核项」一句话与详情标题一字不差：调整范围时先改这句话再同步正文，避免总表和正文说两套话。
- `已否决` 和 `暂缓` 项压缩到 4 行以内移入「暂缓与已否决存档」，不占用活跃审核视野。
- 多个已批准项若涉及同一个精确文件且未声明依赖顺序，机器校验直接报错，防止并行执行互踩。
- 详情小节使用易读排版：`>` 核心结论引用块 + `####` 四级小标题分块（背景、方案对比/规则矩阵、改动要点、涉及文件、验证与验收），多方案与多条件行为用表格呈现，长解释拆成带粗体引导词的短列表；详情内部不写 `###` 三级标题、不写 `- 状态` 行。
- 涉及文件必须放在 `- 涉及：` 行内（可写 `- 涉及：界面 — \`a\`、\`b\`` 这种多行分组写法，机器合并取并集），每个路径用反引号包住；不要把标签改名或在一行内用反引号包非文件词，否则 `PR008` 查重会漏文件。完成后回写记录用不加粗的 `- 验证记录：…` 纯前缀。

## Plan 一致性检查脚本

包内自带零第三方依赖的 Python 标准库脚本 `scripts/plan_check.py`（位于本 Skill 目录下）：

```bash
# 只读检查整个 .plan-runner（含 OVERVIEW 链接）或单个 Plan，绝不修改文件
python3 scripts/plan_check.py check .plan-runner
python3 scripts/plan_check.py check .plan-runner/plans/YYYY-MM-DD-<slug>.md --json

# 整段重写 Prompt 后刷新契约哈希（前置检查不过不写盘，只更新哈希那一行）
python3 scripts/plan_check.py refresh-hash .plan-runner/plans/YYYY-MM-DD-<slug>.md
```

检查内容：状态单源与合法枚举、详情与总表一一对应、手写总数/批次快照句、未收敛待选门禁、已批准任务之间的同文件写入冲突、完成态验证记录、`OVERVIEW.md` 链接与依赖引用完整性，以及 Prompt 契约哈希是否过期。哈希同时绑定计划契约与 Prompt 正文：任何对契约或 Prompt 正文的局部手改都会导致哈希不匹配，强制整段重生成。

## Harness 与宿主 Hook 自动门禁（方案 A + B）

模板默认在标题下带 `<!-- plan-runner: v0.5-strict -->` 标记。**自动拦截只作用于带该标记的 Plan**，仓库里的历史旧格式计划完全不受影响；手动跑 `check` 仍可检查任意旧计划（加 `--strict-only` 则只看标记计划）。

- **方案 B（宿主 Hook 自动拦截）**：包内 `scripts/plan_hook.py` 适配 Kimi Code、CodeBuddy、千问/Qwen（`~/.qwen`）、Cursor CLI 原生（`~/.cursor/hooks.json`）以及 Grok agent-host 接管入口（`~/.grok/hooks/`，覆盖 `cursor-agent` 被接管的情况）、Codex（`~/.codex/hooks.json`）。在 Plan 写入后即时给模型纠错反馈，并在回合结束前（Stop）复核阻断；内置 `stop_hook_active`、`loop_count`/`loop_limit` 与「PostToolUse/Stop 共用同一错误集合指纹、默认最多反馈/拦截 2 次后熔断放行」三重防死循环，整体 fail-open（脚本异常绝不卡死会话），需要硬失败时改用方案 A。状态文件默认写系统临时目录（目录 0700、文件 0600，文件名 `sess-<hash>.json`），内容为触碰过的 Plan 路径与错误指纹计数，不存正文；仅当自身状态文件超过 200 个时清理 48 小时前的旧 `sess-*.json`，不删目录内其他文件。Codex 非托管 Hook 首次需在 CLI 运行 `/hooks` 人工信任（安全设计，不伪造信任哈希）。
  在 `~/.user-agents` 工作台环境下，统一执行 `python3 ~/.user-agents/sync-plan-hooks.py` 接入、`python3 ~/.user-agents/sync-plan-hooks.py --check` 复核，换机由 `restore.sh` 自动恢复。其它机器可按 `SKILL.md` 5.6 节宿主表手工挂接对应命令。
- **方案 A（项目 `.harness` 门禁）**：在已有 `.harness/scripts/verify.sh` 的项目里加入一行子检查（无 `.plan-runner` 自动跳过并返回 0）：

  ```bash
  bash "<SKILL_DIR>/scripts/harness_plan_gate.sh" "<项目根目录>"
  ```

## 过程文件

过程态统一落在项目根目录：

```text
.plan-runner/
├── backlog.md
├── OVERVIEW.md
├── plans/YYYY-MM-DD-<slug>.md
└── archive/
```

`backlog.md` 用 Markdown 表格（`序号 | 想法记录 | 关联进展`）只保留未完成想法的原文，不改写、不堆评审长文或代码细节；评审可行性、优缺点与方案取舍整理进 `plans/` 的逐项审核 Plan，并在「关联进展」列回链。想法在 Plan 中拍板立项或 S 事项完成后，从想法池删除对应行并重排序号。`plans/` 保存事项过程，`archive/` 保存已复盘归档的过程文件。正式交付物只链接，不复制。

## 关键约定

- **任务真源优先**：项目已有任务清单时，以既有任务的状态和验收标准为准，不建立重复任务条目。
- **节点暂停**：每完成一个可验证节点，汇报完成内容、验证结果和下一步，等用户确认后再继续。
- **验证后打勾**：`[x]` 只能在验证通过后使用；阻塞或未确认事项保持 `[ ]`。
- **断线续跑**：新会话优先续跑 `[~]`，否则从第一个 `[ ]` 开始。
- **统一全局忽略**：`.plan-runner/` 只加入本机全局 Git ignore `~/.config/git/ignore`，规则为 `.plan-runner/`；不修改项目 `.gitignore` 或 `.git/info/exclude`。
- **日期与甘特图同步**：L 级总览记录开始日期和完成/状态日期，并用 Mermaid 甘特图展示实际执行区间及状态节点；只把验证通过的事项画为完成，不为未批准事项编造未来排期。

## 前置条件与安全边界

- 需要支持 Skill 的 Agent 宿主。
- 需要 `git` 命令用于检查 `.plan-runner/` 是否被忽略；需要 `python3`（仅用标准库，无需 pip 安装任何包，兼容系统自带 Python 3.9+）运行包内一致性检查与 Hook 脚本，以及 `bash` 运行 `.harness` 门禁包装脚本。若宿主裁剪掉 `scripts/` 目录，核心流程仍可用，但 Plan 机器校验需回到完整 Skill 包运行。
- 不读取 `.env*`、证书或密钥文件。
- 不自动 `git commit` / `push`。
- 不代发布、代上线、代同步测试环境。
- 涉及生产、支付、认证或数据库时，先说明风险和回滚方式，等用户确认。

## 验证

本仓库无第三方运行时依赖。脚本与模板校验使用 Python 标准库 `unittest`：

```bash
python3 -m unittest discover -s tests -v
python3 scripts/plan_check.py check --help
```

`check` 子命令只报告不修改文件；`refresh-hash` 只在非哈希检查与 Prompt 任务覆盖检查全部通过后改写哈希字段。结构自检也可另用外部 Skill Doctor 工具，该工具不属于本包依赖，也不在发布包内。

完整模板、状态规则和触发示例以 [`SKILL.md`](SKILL.md) 为准。
