---
name: se-craft
description: "Software engineering skills for Claude Code, Codex, Cursor, ChatGPT & Antigravity: read-only code & PR review, architecture trade-offs & ADR design, and test-gated behavior-preserving refactoring (with Flutter/Dart & Android/Kotlin guidance). 审查代码、PR 和软件架构，比较设计方案与起草 ADR，或在测试保护下按要求重构。"
metadata:
  version: "0.3.0"
---

# SE Craft

只读审查第一步只加载审查指南。读完以后才查仓库状态，不能与读取指南并行。每次差异检查（含预览、补查与复核）都用 `git --no-optional-locks diff --no-ext-diff --no-textconv` 加所需范围，状态查询用 `git --no-optional-locks status`，依据见审查指南。

按用户要的成果选择步骤，只读取当前需要的指南。以下路径均相对于本文件所在的技能根目录。

| 用户意图 | 指南 | 默认产出 |
| --- | --- | --- |
| 找缺陷、审 diff、检查架构、评估可维护性、询问哪里值得重构 | [se-review](references/se-review.md) | 只读，按影响给出证据与验证方法 |
| 比较方案、决定职责归属、拟定迁移或重构方案、写 ADR | [se-design](references/se-design.md) | 回复中给出提议，按要求写入指定文档 |
| 明确要求动手简化、拆分、内联或消除重复，并保持行为 | [se-refactor](references/se-refactor.md) | 在授权范围内修改，比较变更前后的行为测试 |

- 以用户给出的范围、项目契约和可见材料为准。仅有代码片段、没有仓库或执行工具时，按片段分析，指出仍需验证的部分。
- 审查和建议本身不授权修改。组合请求先取证，再执行已要求的设计或修改。新增功能或改变行为的修复单独说明，避免混入行为保持结论。
- 接受 `scope=macro`（架构）、`scope=micro`（实现）及原有的三个模式名。未指定时根据目标选择。
