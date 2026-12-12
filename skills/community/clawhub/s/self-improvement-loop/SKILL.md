---
name: self-improvement-loop
display_name: "AI自进化闭环-踩坑复盘与索引"
display_name_en: "Self-Improvement Loop"
version: "1.0.0"
license: MIT
author: "VaMoon AI"
homepage: "https://github.com/thitrang20160-cell/vamoon-skills/tree/main/skills/self-improvement-loop"
description: "Read-before-act self-improvement loop for AI agents: pre-task .learnings/INDEX.md lookup, 3-tier capture (note / learning / claim), anti-bloat negative list, 90-day non-destructive archive, and 3x2x30 promotion rules. Zero hooks or companion dependencies. 当用户纠正你（不对/其实是）、命令或接口失败、发现更好做法、知识过期或开工前检索历史教训时使用。Triggers: correction, learnings, 踩坑, 教训, 复盘。"
description_zh: "补齐 AI Agent 自进化缺失的“读取闭环”：开工前检索 .learnings/INDEX.md、三档分级记录（note/learning/claim）、负面清单防膨胀与脱敏、90天无损归档及 3×2×30 晋升规则。零 Hook 零依赖，可独立使用或作为 self-improvement 增强层。"
description_en: "Read-before-act self-improvement loop for AI agents with pre-task .learnings/INDEX.md lookup, 3-tier capture (note/learning/claim), anti-bloat negative list, 90-day non-destructive archive, and 3x2x30 promotion rules. Zero hooks or companion dependencies."
tags:
  - self-improvement
  - agent-memory
  - learnings
  - retrospective
  - context-maintenance
  - workflow
  - productivity
---

# Self-Improvement Loop（AI 自进化闭环）

> **补齐 `self-improvement` 缺失的另一半：什么时候读、记到什么程度、不该记什么、记了往哪去。**
>
> 零 Hook、零外部脚本、零悬空依赖——可**独立使用**于 Claude Code、Codex、Cursor、WorkBuddy、Antigravity、OpenClaw、豆包、Cherry Studio 等任意 Agent 客户端，也可作为 [`pskoett/pskoett-ai-skills`](https://github.com/pskoett/pskoett-ai-skills)（`skills/self-improvement`，MIT）的**增强覆盖层**并存（冲突时以本技能为准，不改动上游目录）。

一句话流程：**动手前查 INDEX → 命中就读原文 → 干活 → 有东西落下就写 → 稳定结论进长期记忆 → 攒够次数才晋升。**

*English TL;DR: Read `.learnings/INDEX.md` before every task that touches code/CLI/APIs → read matched entries → execute → capture into 3 lightweight tiers (`note` / `learning` / `claim`) while filtering out noise & secrets → archive >100-row stale entries without deleting → promote patterns only when `Recurrence-Count >= 3` across 2 distinct tasks within 30 days (with explicit user diff approval before editing `AGENTS.md` / `CLAUDE.md`).*

## 0. 初始化（首次使用）

若项目根目录尚无 `.learnings/` 目录，按需创建并复制本技能 `assets/` 目录下的 3 个模板文件：

- `.learnings/INDEX.md`（参考 `assets/INDEX.md`）
- `.learnings/LEARNINGS.md`（参考 `assets/LEARNINGS.md`）
- `.learnings/ERRORS.md`（参考 `assets/ERRORS.md`）

## 1. 读取触发（Read-Before-Act）

开工前做一次，不要凭感觉判断“算不算大任务”：

1. 列出这次要碰的东西：文件路径、目录、CLI、接口名。
2. 读 `.learnings/INDEX.md`（一张表，控制在 100 行内）。
3. 有同路径 / 同命令名 / 同关键词 → 读对应条目原文。
4. 没有 → 不输出“未命中”之类的话，直接干活。

**硬条件**：要改的文件如果出现在某条目的 `Related Files` 里，必须先读那条再动手。

## 2. 三档记录（3-Tier Capture）

按“下次还要不要用”分档，不要一律穿西装。

### `note` —— 一行

适用：一次性观察、环境事实、还没形成判断的线索。
写法：追加到 `.learnings/LEARNINGS.md` 末尾，一行 `- YYYY-MM-DD｜一句话｜可选：路径`。
不写 ID、不写元数据、**不进 INDEX**。

### `learning` —— 标准块

适用：被纠正、踩坑、发现更好的做法，且下次可能复用。

```markdown
## [LRN-YYYYMMDD-001] correction | knowledge_gap | best_practice

**Logged**: 2026-12-07T14:00:00+08:00
**Priority**: low | medium | high | critical
**Status**: pending

### 结论
一行，能直接当规则用

### 细节
发生了什么、哪里错了、正确的是什么

### 建议动作
具体到命令或文件

### Metadata
- Related Files: path/to/file
- Pattern-Key: 稳定的短横线键，如 build.python-path
- Recurrence-Count: 1
- See Also: LRN-20261101-003
```

同步写进 `INDEX.md` 一行。

### `claim` —— 带维护契约

只有**要长期复用、且会随时间失效**的断言才升这档：依赖版本、外部接口行为、团队决策、平台规则。
在 `learning` 基础上追加：

```markdown
### Context Maintenance
- Decay-Type: reality | decision | dependency | relevance | unknown
- Decay-Rate: fast | medium | slow | durable | unknown（一句话依据）
- Revalidation: 怎么查、什么事件触发重查、查不到时怎么办
- Validation: pending | verified | unresolved｜Last-Validated: 日期或 none
- Disposition: unassessed | retain | revise | externalize | retire
```

沿用核心原则：**分类不等于验证**（默认 `pending`）；不因为“旧”就淘汰；没证据就写 `unknown`，不要编精度。

## 3. 负面清单：不要记什么

- 一条命令 / 一次读文件就能重新确认的（版本号、路径、装没装）
- 一次性口误、笔误
- 已经写在 `AGENTS.md` / `CLAUDE.md` / 项目规则文档里的内容 → 只记指针，不抄正文
- 密钥、令牌、密码、完整环境变量、完整冗长命令输出（严禁落盘明文凭证）
- 判据：**如果 30 天后读它还得回去查原文才能用 → 不值得记**

## 4. `INDEX.md` 索引与归档

`.learnings/INDEX.md` 是唯一检索入口。

```markdown
| Pattern-Key | ID | 一行结论 | 状态 | 复现次数 | 最后验证 |
|---|---|---|---|---|---|
| build.python3 | LRN-20261207-001 | 本机 python3 指向 WindowsApps 存根，脚本统一用 python | resolved | 1 | 2026-12-07 |
```

规则：

- 新增 `learning` / `claim` 必须同步加一行；`note` 不加。
- 同 `Pattern-Key` 再出现 → 不新增行，`Recurrence-Count +1` 并更新“最后验证”。
- 超过 100 行 → 把 `resolved` / `promoted` 且 90 天未被引用的移到 `.learnings/archive/YYYY.md`。**移动不删除、不改状态**，这不是“因为旧所以判定为假”。

## 5. 写完之后往哪去

| 结论性质 | 去处 |
|---|---|
| 稳定事实、用户偏好、跨会话要生效 | 长期记忆（如 `save_memory` / `MEMORY.md`，区分 global / project） |
| 项目硬规则、每次都必须遵守 | 项目 `AGENTS.md` / `CLAUDE.md`，**先给 diff 获同意再写** |
| 需要证据、复现步骤、还没验证 | 留在 `.learnings/` |
| 跨项目通用方法 | 沉淀为独立新技能 |

**不自动追加 `AGENTS.md` / `CLAUDE.md`**：那里是规则书，不是杂记本；修改必须经用户显式同意。

## 6. 晋升规则（`3 × 2 × 30` 门槛）

`Recurrence-Count >= 3` ＋ 跨 **2 个**不同任务 ＋ **30 天**内 → 才晋升。
晋升时只写 **1~3 句“下次怎么做”的预防规则**，不搬运冗长事故复盘。

## 7. 无伴生技能时的优雅降级

若当前环境未安装 `self-healing` / `context-decay` / `learning-aggregator` / `eval-creator` / `simplify-and-harden`，按以下等价动作执行，不报错、不空转：

- 需要 `self-healing` → **当场修 → 跑一遍验证 → 再记 `ERR-`**，不额外建 `HEALS.md`。
- 需要 `context-decay` 深度核查 → 按第 2 节 `claim` 的 5 个字段手工补齐。
- 需要 `learning-aggregator` 出 gap report → 直接扫描 `INDEX.md` 中 `Recurrence-Count >= 2` 的行汇总。

## 8. 错误条目（`ERRORS.md`）

命令 / 接口失败记 `.learnings/ERRORS.md`，五项即可：`ID / 命令 / 报错摘要（脱敏） / 原因判断 / 修法`。
可复现才写复现步骤；用户主动打断（interrupt）不算失败。

## 9. 相对经典 `self-improvement` 的核心改进

1. **补齐读取闭环**：新增开工前检索触发条件、硬性 `Related Files` 检查与 `INDEX.md` 唯一入口（避免“只写不读”）。
2. **三档分级记录**：取消“所有条目都必须填维护契约”的过重仪式感，降低 token 与书写噪音。
3. **内置负面清单**：明确 30 天复用判据与脱敏红线，防止 `.learnings/` 膨胀和泄露密钥。
4. **明确晋升去向**：清晰拆分长期记忆 / `AGENTS.md`（先 diff 后写）/ `.learnings/` / 新技能四类落点。
5. **消除悬空引用**：对常见伴生技能给出可直接落地的本地等价降级动作。
6. **零 Hook 跨平台**：不依赖 `${CLAUDE_PLUGIN_ROOT}` 或 `PostToolUseFailure` 等特定客户端 Hook，纯 Markdown 开箱即用。
7. **自带轻量模板**：内置 `assets/INDEX.md`、`assets/LEARNINGS.md`、`assets/ERRORS.md`，零外部路径依赖。

## 致谢与许可

- 本技能受 [`pskoett/pskoett-ai-skills`](https://github.com/pskoett/pskoett-ai-skills)（`skills/self-improvement`，MIT License）启发并保持 `.learnings/` 目录与 `LRN-` / `ERR-` / `3×2×30` 晋升门槛兼容，正文与模板为独立编写。
- 开源协议：**MIT License**（VaMoon AI / 中山万木生光人工智能科技有限公司）。
