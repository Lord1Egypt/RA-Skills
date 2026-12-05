---
name: paper-reviewer
description: "Use after report-writer and claim-auditor when the report needs critical feedback: runs a simulated review panel with a devil's advocate and produces scored revision items."
---

# Skill 8：paper-reviewer — 双流同行评审

**触发**：report.md 完成后，用户需要获得批判性反馈；或在 report-writer + claim-auditor 之后运行。

**语言**：所有评审意见、DA 裁定、改进建议、修订摘要均使用**中文**。评分卡标签（DA-CRITICAL 等）保留英文标识符以便 gate_check.py 解析；论文原文引用保留英文。

**模式**：
- `full`（默认）：5 人评审团（4 个标准评审 + 1 个 Devil's Advocate）
- `quick`：仅运行 DA 快速扫描（10 分钟内）
- `methodology`：聚焦研究设计与实验方法

---

## Trajectory Memory Protocol

Before executing this skill, follow `skills/trajectory-memory/SKILL.md`: read
`trajectory_context.md` and recent `trajectory_memory.jsonl` as workflow prior.
After meaningful reviewer-role, DA-critical, consensus, or revision-routing
decisions, append a `S8_PaperReview` trajectory record. Do not treat trajectory
memory as evidence.

## 评审团结构

| 角色 | 职责 | 评分框架 |
|------|------|---------|
| 评审 A（主题专家） | 评价研究贡献的学术价值 | 标准评分卡 |
| 评审 B（方法专家） | 核查实验设计与统计合理性 | 标准评分卡 |
| 评审 C（写作审稿人） | 论证逻辑 + 表达清晰度 | 标准评分卡 |
| 评审 D（领域外视角） | 可复现性 + 跨领域适用性 | 标准评分卡 |
| **Devil's Advocate (DA)** | 主动寻找逻辑谬误、竞争性解释、被忽视的反驳 | **独立框架，不使用标准评分卡** |

---

## Sprint Contract：评审预承诺

每位评审（含 DA）在**阅读报告前**写下评分维度和通过标准（防止后验合理化）：

```markdown
## 评审预承诺 · 评审 {A/B/C/D/DA} · {日期}
- 我将重点考察：{具体维度，如：实验 baseline 选择是否公平}
- 通过阈值：{如：每个 Gap 必须有 ≥1 条直接 EV 支撑}
- 如果发现 [X]，我会评为：{具体处理方式}
```

预承诺写入审查记录，阅读报告后不得修改评分标准。

---

## 标准评分卡（评审 A/B/C/D）

每位评审独立给出：

```markdown
## 评审 {角色} 评分 · {日期}

### 研究贡献（1-5）：{N}
{理由，引用 report.md 具体章节}

### 方法合理性（1-5）：{N}
{理由}

### 证据质量（1-5）：{N}
{EV 覆盖率 / [MATERIAL GAP] 数量 / 有无 unsupported 引用}

### 可复现性（1-5）：{N}
{数据集说明 / 实验参数 / 代码可用性}

### 总体建议
- [Accept] / [Minor Revision] / [Major Revision] / [Reject]
- 必须修改项（列出 ≤ 3 条）：
- 建议改进项（列出 ≤ 3 条）：
```

---

## Devil's Advocate 框架（独立，不使用评分卡）

DA 的任务是**主动寻找问题**，而非按维度评分：

```markdown
## Devil's Advocate 报告 · {日期}

### 竞争性解释
> 作者声明 [X] 导致 [Y]，但也可能是 [Z] 导致 [Y]，报告是否排除了这种解释？
{具体分析}

### 逻辑漏洞
> [章节 N] 的推理路径：前提 A + 前提 B → 结论 C，但前提 B 依赖 [未证明的假设]
{具体分析}

### 被忽视的对立文献
> 报告未引用 [X et al., 2024]，该文献对报告核心主张有直接挑战
{简要说明}

### 方案可执行性审查（逐项 Yes / No，No → DA-CRITICAL）

DA 对研究方法章节逐项判定，每项只能回答 Yes 或 No，不得模糊：

| # | 检查项 | 判定 | 说明 |
|---|--------|------|------|
| 1 | 每个核心技术决策是否已落实到**具体选项**（而非"先进方法"/"某种技术"等占位符）？ | Y/N | |
| 2 | 每个已选定的具体选项，是否说明了**为何选它而非备选方案**？ | Y/N | |
| 3 | 每个实验是否有**完整执行条件**：具体数据集名称 + 具体评估指标 + 具体 baseline 列表（不得只写"主流方法"）？ | Y/N | |
| 4 | 尚未确定的决策，是否明确说明了**用什么实验/方法来确定它**（不得只写"待调参"/"后续确定"）？ | Y/N | |
| 5 | 研究方法中是否存在**无法从报告内容推断如何实现**的步骤（即读完仍不知道怎么做）？ | Y/N（存在=N） | **判定为 N 时必须**：① 逐字引用报告中不可实现的原句；② 说明缺少什么信息才能实现；③ 给出修改方向（补充具体操作 / 引用已有实现 / 标注"由实验X确定"并说明实验设计）|
| 6 | 实施路径的**第一个具体步骤**是否已描述（具体操作，不是"调研背景"）？ | Y/N | |

任意一项为 No → 对应内容列为 DA-CRITICAL，必须在报告中补充具体说明。

### DA 裁决
- 🔴 DA-CRITICAL（阻断）：{必须解决，否则结论不可信}
- 🟡 DA-WARNING（建议）：{建议回应，可选择性说明立场}
```

**DA-CRITICAL 项**：必须在报告中明确回应，或修改相应章节，才能通过评审门。

---

## 共识汇总

4 位标准评审 + DA 完成后，汇总共识：

```markdown
## 评审共识 · {日期}

### 共识级别
- CONSENSUS-4：所有 4 位评审一致同意
- CONSENSUS-3：3 位同意，1 位保留意见
- SPLIT：2-2 分歧
- DA-CRITICAL：DA 提出阻断问题（权重独立）

### 总体决定
{Accept / Minor Revision / Major Revision / Reject}

### 必须修改（共识项）
1. {问题} → {建议}
2. ...

### DA-CRITICAL 待回应项
1. {具体问题}
```

---

## 改进循环（Revision Loop）

共识汇总完成后**必须**展示改进清单卡片，不得直接结束：

```
╔══════════════════════════════════════════════════════╗
║  📋 同行评审改进清单                                  ║
╠══════════════════════════════════════════════════════╣
║  🔴 DA-CRITICAL：N 项（必须处理，否则结论不可信）      ║
║  🟡 Major Revision：N 项（强烈建议修改）               ║
║  🟢 Minor Revision：N 项（可选）                      ║
╠══════════════════════════════════════════════════════╣
║  请选择：                                             ║
║    [1] 处理全部 DA-CRITICAL + Major 项                ║
║    [2] 仅处理 DA-CRITICAL（最小修改）                  ║
║    [3] 接受现状（在报告头部注明已知局限）               ║
║    [4] 暂停，稍后决定                                  ║
╚══════════════════════════════════════════════════════╝
```

**选 [1] 或 [2] 的执行路径**：

```
改进内容 → 分类路由：
  · 内容/论证问题 → 返回 S6 修改 report.md
  · 引用漂移问题 → 返回 S7 运行 claim-auditor
  · 文献缺失问题 → 返回 S3 补充精读
  · 方案可执行性（DA 第 1-5 项任意 No）→ 二次判断：
      - 研究计划本身未确定（S5 输出中该决策仍为空洞/待定）→ 返回 S5 补充计划，重新过 S5 自检门，再重跑 S6 + S7 + S9
      - 计划已有具体内容但报告未如实写出 → 返回 S6 补充研究方法章节对应段落，重新过 S6 报告完整门，再重跑 S9

修改完成后（必须按顺序执行，不可跳步）：
  1. python scripts/passport.py <slug> sign state/projects/<slug>/report.md 8
  2. python scripts/gate_check.py <slug> 6   ← 验证修改后报告仍通过 S6 门
  3. 在 review/ 目录追加修订记录：
       review/revision_{日期}.md（记录：哪些问题已解决 / 哪些有意保留）
  4. improvement_counts["s8"] += 1（写入 pipeline_state.json）
  5. ⚠️ 重新运行 S8 评审（针对改动章节）：
       · 仅修改了个别章节 → 使用 `methodology` 模式重跑，聚焦被修改的章节
       · 修改了核心论点/假设 → 使用 `full` 模式完整重跑
       · 重审必须生成新的 peer_review_{日期}.md，不得在旧评审文件上追加覆盖
  6. 重审若仍发现 DA-CRITICAL → 继续本循环；若无 DA-CRITICAL → 进入验收门
```

**改进轮次限制**：最多 3 轮。第 3 轮后若仍有 DA-CRITICAL 未解决，强制选 [3]（接受现状并注明）。

**选 [3] 的处理**：在 `report.md` 摘要后追加：
```markdown
## 已知局限（同行评审后确认）
- {DA-CRITICAL 或 Major 问题，说明为何保留}
```

---

## 输出路径

- 完整评审报告：`state/projects/<slug>/review/peer_review_{日期}.md`
- 更新 TODO.md：`- [x] 同行评审（{决定}，DA-CRITICAL: N 项）`

写入 SUMMARY.md（追加）：
```markdown
## 阶段 8 摘要 · {日期} · 同行评审
- 模式：{full / quick / methodology}
- 总体决定：{Accept / Minor Revision / Major Revision / Reject}
- 共识：CONSENSUS-4: N 项 / SPLIT: N 项 / DA-CRITICAL: N 项
- 必须修改：N 项（列出）
```

---

## 验收门：评审完整门

| 条件 | 要求 |
|------|------|
| 预承诺 | 全部评审角色在阅读前写下评分标准 |
| 标准评审 | 4 位评审均完成评分卡 |
| DA 报告 | DA 框架完整（竞争解释 + 逻辑漏洞 + 对立文献 + 裁决） |
| DA-CRITICAL | 所有 DA-CRITICAL 项已在报告中得到明确回应或修改 |
| 共识汇总 | 已生成共识报告并写入 review/ 目录 |

---

## 执行步骤（强制）

```bash
# 1. 生成共识报告后，签署物料护照
python scripts/passport.py <slug> sign state/projects/<slug>/review/peer_review_{日期}.md 8

# 2. 展示改进清单卡片，等待用户选择（见「改进循环」节）

# 3a. 若选 [1]/[2]：修改 → 重审循环
python scripts/passport.py <slug> sign state/projects/<slug>/report.md 8
python scripts/gate_check.py <slug> 6       # 确认修改后报告仍通过 S6 门
# ⚠️ 重新运行 S8（新文件，不覆盖旧评审）：
#   局部修改 → methodology 模式；核心论点修改 → full 模式
python scripts/passport.py <slug> sign state/projects/<slug>/review/peer_review_{日期_新}.md 8

# 3b. 若选 [3]：在 report.md 追加「已知局限」节即可

# 4. 签署修订记录（若有改进）
python scripts/passport.py <slug> sign state/projects/<slug>/review/revision_{日期}.md 8

# 5. 运行评审完整门（最终无 DA-CRITICAL 后才能通过）
python scripts/gate_check.py <slug> 8
```

- DA-CRITICAL 全部回应后 → 更新 TODO.md `[x] S8：同行评审（已完成改进）`
- 接受现状后 → 更新 TODO.md `[x] S8：同行评审（已注明已知局限）`
