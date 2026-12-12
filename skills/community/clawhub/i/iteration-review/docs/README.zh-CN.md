<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | 简体中文 | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

用于迭代后代码审阅与分步重构的 Agent 技能。

默认检查本次迭代改动的模块，以及直接调用它们的代码和共用接口（也可以指定审阅整个项目）。改动任何文件前，先给出带具体位置和依据的分级报告等你确认；确认后再分步重构，哪一步跑出新报错就只回退这一步。

## 工作流程

1. **阶段一：界定范围与只读检查**：先读项目规范和说明文档，划定本次迭代范围并排除构建产物、缓存和第三方代码。在不改任何文件的前提下，重点查六类问题：代码与规范、注释或文档脱节；大文件职责混杂、循环依赖等结构问题；重复逻辑和可抽离的公共模块；死代码与迭代残留；并发、数据一致性与安全隐患；关键路径缺少测试。
2. **阶段二：分级报告与确认**：按 P0 / P1 / P2 分级并统一编号，写清每条问题的位置、原因、建议改法、影响和风险；无法自动修改的条目单独列在人工核验区。停下来等你选好要修的编号再动手（没发现需要修复的问题就直接汇报结果并结束）。
3. **阶段三：分步重构与复核**：确认后先记下改动前的检查状态，按“补测试 → 修 P0 → 拆分与解耦 → 清理与改文档”的顺序分步推进（按需加载 [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) 和 [`references/stop-loss.md`](../references/stop-loss.md)）；哪一步引入新报错，就只回退这一步。全部完成后，逐项复查原问题是否解决、有无新增同类隐患，再重跑项目的静态检查、测试和构建。

完整 Agent 指令见 [SKILL.md](../SKILL.md)。

## 快速开始

通过 [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) 安装到单个项目，或加 `-g` 全局安装：

```sh
# 项目级安装
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# 全局安装
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

安装后，在新会话中尝试以下请求：

> 帮我 review 一下这次迭代的改动，看看有没有违反项目规范、耦合过重或重复的代码，先出报告别改文件。

> 用 iteration-review 做一次全项目 Review，按 P0/P1/P2 列出问题。

看完报告后，直接按编号告诉它要修哪些：

> 修 1-3 和 5。

### 手动安装

将整个 `iteration-review` 目录（包含 `SKILL.md`、`references/` 与 `LICENSE`）复制到客户端支持的项目级或全局技能目录。本技能遵循 [Agent Skills 规范](https://agentskills.io/specification)。

| 客户端 | 项目级技能目录 |
| --- | --- |
| Codex、Cursor、Gemini CLI、OpenCode、GitHub Copilot CLI、Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot（VS Code） | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | Agent 工作区内的 `skills/iteration-review/` |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

其他客户端和对应的全局目录请查阅官方文档：[客户端目录参考](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code 技能目录](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## 许可证

[MIT](../LICENSE)
