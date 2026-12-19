---
name: gssc-context-feeder
display_name: "GSSC 上下文投喂器"
display_name_en: "GSSC Context Feeder"
description: 把用户提供的零散原始资料（粘贴文本、文件、笔记、对话片段、约束条件）通过 GSSC 流水线（采集→筛选→结构→压缩）处理成「高质量、可直接投喂 AI 的上下文包」，提升后续 AI 任务的准确性与效率。Trigger when the user wants to optimize/prepare/compress material before feeding an AI — e.g. "帮我整理这段资料喂AI", "优化一下给AI的上下文", "GSSC 一下", "把这几份材料压成AI能用的上下文", "给AI投喂前先理一理". Does NOT trigger on generic "总结/摘要/写文档" requests that don't aim at preparing context for an AI call.
description_zh: "把零散资料（文本/文件/笔记/对话片段）经采集→筛选→结构→压缩四步，整理成 AI 可直接使用的高质量上下文包。"
description_en: "Turn scattered raw material into a high-quality, AI-ready context pack via the GSSC pipeline: gather, screen, structure, compress."
version: 1.0.1
author: dzz-777
examples_zh:
  - "把这几份材料压成AI能用的上下文"
  - "帮我整理这段资料喂AI"
examples_en:
  - "Compress these documents into an AI-ready context pack"
  - "Organize this material before feeding it to the AI"
allowed-tools:
  - Read
  - Write
  - Glob
  - Grep
  - AskUserQuestion
triggers:
  - 优化给AI的上下文
  - 整理资料喂AI
  - GSSC
  - 上下文投喂
  - 压缩资料给AI
  - 准备AI资料
  - 投喂前理一理
tags:
  - context-engineering
  - gssc
  - 上下文工程
  - prompt
agent_created: true
---

# GSSC 上下文投喂器（gssc-context-feeder）

## Overview

你给 AI 投喂的资料质量，直接决定 AI 输出质量——这是《从零开始构建智能体》（Hello-Agents，第 9 章「上下文工程」）的核心心法。书里把"每次调用大模型前如何拼装恰当上下文"提炼成一条 **GSSC 流水线**：**G**ather（采集）→ **S**elect（筛选）→ **S**tructure（结构化）→ **C**ompress（压缩）。

本 Skill 把这条流水线封装成可复用的工作流：你丢来任意原始资料，我按 GSSC 四步处理，回吐一份**「上下文包」**——你可以直接粘贴进任何 AI 对话（含 WorkBuddy），让 AI 一上来就拿到了"对的料、对的顺序、不超限、不丢重点"。

> 来源说明：GSSC 概念来自 Datawhale《从零开始构建智能体》第 9 章 `ContextBuilder` 组件。本 Skill 是其**工程化心法的无代码落地版**——不需要 Python，由我（Agent）直接执行四步。

## When to use（适用场景）

- 手头有一堆零散材料（笔记、文章片段、文件、对话记录），要让 AI 干一件事，但不知怎么喂
- 觉得"AI 没理解我意思 / 答非所问"，怀疑是上下文没给对
- 要跨多轮、跨会话给 AI 持续投喂资料，希望标准化
- 准备把某段资料交给另一个 Skill / Agent 前做预处理

## GSSC 四步操作细则

**1. Gather（采集）— 全量汇集候选信息，不丢源**
- 收集用户提供的所有材料：粘贴文本、指定的文件路径（用 Read/Glob 读取）、已知约束/系统指令、对话上下文。
- 容错：某个源读不到/为空，跳过并标注，不中断整体。
- 优先级：用户明确说的"目标/约束/系统指令"标记为**最高优先级，永远保留**，不参与后续打分淘汰。
- 输出：一份「候选信息清单」（带来源标注）。

**2. Select（筛选）— 按相关性+新近性评分，淘汰噪音**
- 对齐用户的**真实任务目标**，对每条候选打分：高相关 / 中 / 低 / 无关。
- 删掉：重复、过时、与任务无关、纯铺垫无信息量的内容。
- 系统指令/硬约束始终保留（即使"看起来不重要"）。
- 这是整条流水线的**核心**，直接决定最终上下文质量——宁缺毋滥。

**3. Structure（结构化）— 把选中的信息拼成有序上下文**
- 按以下顺序组织（详见 `references/output_template.md`）：
  1. 任务目标 / 系统指令（永远置顶）
  2. 关键约束与边界
  3. 核心资料（按逻辑而非时间顺序）
  4. 待澄清问题 / 已知空白
- 保证 AI 读取顺序符合"先定调、再给料、最后留口子"。

**4. Compress（压缩）— 智能摘要，守住关键，不爆窗口**
- 对冗长部分做摘要/提炼，保留事实与论点、去掉铺陈。
- **`reserve_ratio` 原则**：系统指令、硬约束、关键事实，无论怎么压都**不被裁掉**（对应书里 `reserve_ratio` 参数思想）。
- 如材料极长，分块压缩，并在包内标注"已压缩，原始见 X"。

## Input（用户给什么）

- 原始资料：直接粘贴、文件路径、或"去读某个文件"
- 任务目标：想让 AI 拿这份上下文去干啥（必需，决定 Select 的评分标准）
- 约束（可选但推荐）：长度/格式/不可删内容/受众

## Output（产出什么）

一份 **「上下文包」Markdown**，存到用户指定或默认路径，并展示给用户。格式严格遵循 `references/output_template.md`。用户可一键复制粘贴进任意 AI 对话。

## Worked Example

用户：「帮我把这几段关于某品牌方法论的笔记整理成给 AI 的上下文，我要让 AI 帮我起草一个客户提案框架」

→ Gather：汇集 3 段笔记 + 用户目标 + "必须保留区别方法论三步走"约束
→ Select：剔除两段过时草稿、保留方法论要点与约束
→ Structure：置顶"起草客户提案框架"目标 → 约束 → 方法论核心 → 待补客户信息
→ Compress：把长篇笔记压成要点卡片，但"三步走"原文保留
→ 回吐 `GSSC_上下文包_客户提案框架.md`

## Anti-patterns（别这么干）

- ❌ 把 GSSC 当成"全文摘要"——它本质是**为 AI 调用做上下文工程**，不是给人看的总结。
- ❌ Select 阶段不对照任务目标，凭"看着重要"打分 → 必偏。
- ❌ Compress 把用户的硬约束一起压没了 → 违反 `reserve_ratio` 原则。
- ❌ 触发词外的"总结/写文档"需求也走本 Skill → 那是别的任务。

## Notes

- 本 Skill 是**方法论工具**，非每任务必用；材料本就干净时直接给 AI 即可。
- 产出的上下文包是"中间产物"，最终交给哪个 AI/Skill 由用户决定。
- 对 AI 保持质疑：压缩后的关键事实如有不确定，包内标注「待核验」，不把 AI 结论当真理。
