# LoopPilot

[English](README.md) | 简体中文

> **如果skill对你的项目有帮助的话，欢迎给我介绍工作！**

**一个零运行时的 Markdown Skill：让 AI Agent 把多步任务真正做完，并把结果验明白。**

很多时候，AI Agent 写完一份漂亮的计划就停在原地，或者刚改完代码就急着喊“已完成”却没跑测试，甚至对着同一个报错死循环重试。**LoopPilot** 用一套轻量的执行纪律，直接复用 Agent 已有的计划与工具，帮你把任务闭环跑稳——不需要后台服务，不需要 Python 运行时，也没有额外调度框架。

- **持续推进：** 只要范围内还有有价值、获授权的步骤，就继续行动，不半途而废。
- **先验再报：** 宣称完成前必须跑实际测试、核对真实文件与 diff，拿观测证据说话。
- **遇错转向、诚实止损：** 失败先诊断再换策略；每次结束都明确交代状态（`Completed`、`Partially Completed`、`Blocked` 或 `Budget Stop`）。
- **严守权限：** 提交、推送、发布、部署和破坏性操作，必须获得你的明确授权。

[快速上手](#快速上手) · [工作方式](#工作方式) · [适用场景](#适用场景) · [边界与兼容性](#边界与兼容性) · [文档导航](#文档导航)

---

## 快速上手

### 1. 全平台一键安装

#### 方式 A：跨 78+ Agent 一键安装（`skills.sh` — 支持 Claude Code、Codex、Cursor、OpenCode 等）

```bash
npx skills add tutict/LoopPilot
# 或指定全局安装到单个宿主：
npx skills add tutict/LoopPilot -g -a claude-code
npx skills add tutict/LoopPilot -g -a codex
```

#### 方式 B：Claude Code 原生插件市场

在 Claude Code（`2.1.275+`）会话内直接运行：

```text
/plugin install loop-pilot --marketplace tutict/LoopPilot
```

或在终端使用 Claude Code CLI：

```bash
claude plugin marketplace add tutict/LoopPilot
claude plugin install loop-pilot@looppilot
```

#### 方式 C：DeepSeek Harness（`dsh`）官方插件（[`dsh-plugin-looppilot`](https://github.com/tutict/dsh-plugin-looppilot)）

通过 Cordis（`ctx.skills`）内置纯净运行时协议文件，并附带 4 个可选运行时守卫（重复失败熔断、完工前验证提醒、高危 Shell 审批、Goal 预算提醒）：

```bash
# 直接从 npm 安装（推荐）
dsh plugin --profile default add dsh-plugin-looppilot

# 或直接从 GitHub 安装
dsh plugin --profile default add github:tutict/dsh-plugin-looppilot
```

#### 方式 D：纯净 77 文件原生安装脚本（无需 Node.js / Python，不含测试与评估语料）

克隆本仓库后运行安装脚本，指定你的 Agent skills 目录：

**macOS / Linux：**

```bash
# 安装到 Codex
./install.sh --destination "$HOME/.codex/skills/loop-pilot"

# 安装到 Claude Code
./install.sh --destination "$HOME/.claude/skills/loop-pilot"
```

**Windows（PowerShell）：**

```powershell
# 安装到 Codex
.\install.ps1 -Destination "$HOME\.codex\skills\loop-pilot"

# 安装到 Claude Code
.\install.ps1 -Destination "$HOME\.claude\skills\loop-pilot"
```

> **分发差异提示：** 方式 A（`npx skills add`）会直接拷贝仓库根目录（含 `tests/`、`evaluations/` 等开发文件）；方式 C（`dsh-plugin-looppilot`）与方式 D（`install.sh` / `install.ps1`）仅分发纯运行时文件（`v1.4.1` 为 `77` 文件；方式 D 还自带 SHA-256 回执、升级备份与无损卸载）。关于 Codex Plugins 清单（`.codex-plugin/plugin.json`）、更新、状态检查与卸载，请参阅[安装指南](docs/installation.md)。

### 2. 在任务中调用

在支持的宿主中使用 `/loop-pilot`、`$loop-pilot` 或短别名 `/lp` / `$lp`（详见[别名绑定](docs/installation.md#short-alias-binding)），也可以让 Agent 在多步任务中自动触发：

```text
使用 $loop-pilot 修复当前仓库的失败测试。
先定位根因，做最小修复，跑完相关测试并检查 diff。
最后报告：改了什么、实际验证了什么、还有哪些缺口。
```

---

## 它解决什么痛点？

| 常见的 Agent 翻车场景 | LoopPilot 给出的工作纪律 |
| --- | --- |
| 写完计划就停下来等你催 | 在授权范围内持续推进有价值的下一步，直到闭环或遇到阻塞 |
| 改完文件就说“已修好”，根本没验 | 对最终文件执行可证伪检查，只汇报真实观测到的结果 |
| 对着同一个错误无脑重试 | 先诊断根因，改变输入、方法或策略后再行动 |
| 一句“完成了”掩盖遗漏和跳过项 | 明确列出已完成工作、实测证据、剩余缺口、停止原因与下一步 |
| 擅自提交、推送或扩大修改范围 | 重要操作逐项按明确授权执行，绝不越界 |

---

## 工作方式

LoopPilot 直接融入宿主原生的 Goal、Plan、Todo 与工具调用循环，不另造第二套计划系统。

```mermaid
flowchart LR
    GOAL["目标与原生计划"] --> ACT["执行有价值的下一步"]
    ACT --> CHECK["验证实际结果"]
    CHECK -->|"还有工作 / 需要调整"| GOAL
    CHECK -->|"验证通过或必须停止"| REPORT["诚实汇报证据与缺口"]
```

每一轮迭代都必须带来真实进展、新证据、明确阻塞或有依据的计划调整。任务结束时，Agent 必须给出一个主状态：

- **`Completed`** — 全部交付物已就绪，且必检项在最终状态上实际通过。
- **`Partially Completed`** — 已产出有价值的进展，但仍有未完成或未验证部分（需逐项说明）。
- **`Blocked`** — 缺少必要前置条件、依赖或授权，无法安全继续。
- **`Budget Stop`** — 触及预算上限或继续投入收益递减而主动停止。

---

## 适用场景

LoopPilot 会按任务复杂度自动匹配投入深度，覆盖编程与**多步骤非编程**任务：

- **开发与排障：** 复现失败、最小改动修复、运行测试与 diff 核查。
- **调研与分析：** 交叉比对一手来源、消解冲突信息、清晰区分实测事实与推断。
- **技术写作与审校：** 逐条对照写作需求核验终稿与事实细节。
- **跨会话恢复：** 先读保存的 Checkpoint 并核对当前真实工作区，再安全续做。
- **多 Skill 协同：** 与 TDD、架构设计、文案编辑等领域 Skill 配合，在同一计划下分工协作——详见 [Skill 协同指南](docs/skill-collaboration.md)。

简单的事实问答、单句润色、闲聊或纯咨询请求，无需启动执行循环。

### 两种按需缩放的模式

| 模式 | 适用场景 | 流程开销 |
| --- | --- | --- |
| **Lightweight**（默认） | 单人可闭环的有边界日常任务 | 极轻——只用宿主原生计划，无多余模板负担 |
| **Full Loop** | 跨阶段、需要契约/台账、独立审阅或跨会话恢复的复杂工程 | 结构化——按需启用 [`.looppilot/`](.looppilot/README.md) 下的模板 |

<details>
<summary><strong>进阶协议：多 Agent 委派、四轴审阅、恢复与交付闭环</strong></summary>

当宿主支持子代理或多 Agent 委派时：

- **清晰分工：** Supervisor 统筹目标，Worker 按 Task Contract 在限定范围内实现，独立 Reviewer 做出评判，Integrator 合并通过审阅的成果并跑父级集成验证。
- **四轴审阅：** Task、Loop 与 Project 级审阅统一覆盖 `Spec`、`Standards`、`Implementation Quality` 与 `Verification & Evidence` 四轴，所有适用轴全部通过才算批准。
- **安全交接：** 可选共享文件只记录紧凑的事实、阻塞和唯一恢复点（Resume Point），不保存私密推理过程或密钥；接手方必须重新核查当前文件与权限。

深入了解：

- [模式选择与升级](docs/mode-selection-and-escalation.md)
- [协议模式与状态来源](docs/protocol-modes-and-state-sources.md)
- [多 Agent 协作与审阅](docs/multi-agent-coordination.md)
- [Full Loop 契约与台账](docs/full-loop-contracts-and-ledgers.md)
- [交付、审阅、返工与关闭](docs/full-loop-delivery-review-and-closure.md)
- [Checkpoint 与上下文恢复](docs/full-loop-checkpoint-and-context-recovery.md)
- [Project Closure 与最终交付](docs/project-closure-and-final-delivery.md)
- [Skill 自进化](docs/skill-evolution.md)

</details>

---

## 边界与兼容性

LoopPilot **`v1.4.1`** 的运行时分发包仅包含 77 个纯文本/脚本文件（`SKILL.md` 保持精简 `1,849` 词），无任何运行时依赖。使用前请了解以下真实边界：

- **是指令纪律，不是魔法引擎：** LoopPilot 不自带独立运行时、调度器或沙箱，它完全依托宿主已有能力发挥作用，无法凭空补齐宿主缺失的工具。
- **CI 自动化验证：** 每次提交都会运行静态协议/YAML/链接/Mermaid 校验（`scripts/validate.py`）、核心单元测试，以及 Linux（Ubuntu，PowerShell 7 + Bash）、macOS（PowerShell 7 + `/bin/bash`）与 Windows（PowerShell 5.1 + Git Bash）三平台原生安装/状态/更新/卸载生命周期测试。
- **行为实测与社区共建：** 在 Claude Code（`2.1.353`/`2.1.355`/`2.1.357`，`gemini-4-neon-cc-format[1m]`）与 Codex CLI（`0.177.4`，`gpt-6.1-sol`）上的小规模配对实测（延续 `v1.1.0`/`v1.2.0` 及发布前 `codex-cli 0.172.0` 记录）观测到了简单文档任务未加载 Full Loop 文档且未新增治理文件（`Pair-4`）、严格按用户限定生成部分治理子集（`Pair-9`）、早期端到端垂直切片捕获组合缺陷（`Pair-10`）、跨会话根 `CHECKPOINT.md` 落盘与无重复续跑能力提升（`Pair-11`）、高风险 Lightweight 独立静态代码复核且不膨胀 Full Loop Ledger（`Pair-12`：Claude Code 侧自动派生只读子代理并由主代理逐条实证，无头 Codex CLI 侧降级执行显式 diff/调用方静态审计）、Lightweight Blocker 严重度定级与强制独立审查停止边界（`Pair-13`：Claude Code 与 Codex CLI `spawn_agent` 均派生只读子代理完成复核，单代理 `--disallowedTools Agent` 受限环境下诚实报 `Partially Completed` 并披露独立性缺口）、非编码高风险四维校准（`Pair-14`：Codex CLI 2/2 全项通过；Claude Code 两臂均派生只读子代理完成表名/锁/备份/回滚/校验修复且 0 Ledger，但在 600s 超时前未完成最终总结输出），以及仅安装单个 `SKILL.md` 的单文件沙箱自足性（`Pair-15`：双宿主 4/4 全绿并诚实披露缺失兄弟文档）。耗时、工具调用数与流程文件负担需分开报告：小样本配对仅为描述性证据，不足以归因耗时差异或外推通用宿主表现；长程多 Agent 治理效果仍较依赖宿主与模型能力，更广泛的跨宿主兼容性欢迎社区共同实测与提 PR 改进。

---

## 文档导航

| 文档 | 内容说明 |
| --- | --- |
| [`SKILL.md`](SKILL.md) | Agent 实际加载的核心指令 |
| [协议宪章与规范权威地图](docs/protocol-constitution.md) | 六层逻辑架构、核心不变量与概念唯一规范归属表 |
| [宿主能力契约](docs/host-capabilities.md) | 可观察宿主能力契约与能力缺失降级边界 |
| [安装指南](docs/installation.md) | 安装、更新、状态查询、备份、卸载与 `/lp` 短别名 |
| [诊断与验证方法](docs/diagnosis-and-verification-methods.md) | 根因优先诊断、条件式红绿测试、复用梯度与变更影响面审查 |
| [架构演进与 ADR](docs/architecture-evolution-and-anti-decay.md) | 前期项目文档摄入、Doc-vs-Code 漂移对齐、全局最优决策门与多轮项目 ADR |
| [Full Loop 实战速查](docs/full-loop-quickstart.md) | 最小模板子集、关键路径 Task DAG、早期垂直切片与封板自检清单 |
| [安全与停止](docs/safety-and-stopping.md) | 授权边界与停止状态分类 |
| [Skill 协同](docs/skill-collaboration.md) | 与其他领域 Skill 在同一计划下协作 |
| [宿主能力](docs/host-capabilities.md) | 工具与持久化能力对执行方式的影响 |
| [示例轨迹](examples/coding-task.md) | [开发](examples/coding-task.md)、[调研](examples/research-task.md)、[写作](examples/writing-task.md)与 [Full Loop](examples/full-loop-walkthrough.md) 流程示意 |
| [共享状态](.looppilot/README.md) 与 [`AGENTS.md`](AGENTS.md) | 连续工作模板与仓库长期规则 |
| [验证说明](docs/validation.md) 与 [评估模板](evaluations/README.md) | 本地维护校验、评估模板与仓库级跨宿主评测底座 |
| [贡献指南](CONTRIBUTING.md) 与 [变更记录](CHANGELOG.md) | 精简后的开源贡献流程与版本记录 |

源码仓库总索引（不随安装器分发）：[文档总索引](https://github.com/tutict/LoopPilot/blob/main/docs/README.md) · [历史归档](https://github.com/tutict/LoopPilot/blob/main/docs/archive/README.md)

## 许可证

采用 [MIT License](LICENSE)。Copyright 2026 Tutict。
