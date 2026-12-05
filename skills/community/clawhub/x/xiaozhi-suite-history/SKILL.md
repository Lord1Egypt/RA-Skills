---
name: xiaozhi-suite-history
description: '📜 小智历史导师套件：史料实证四步解析、时空纪年与中外对照轴、开放性论述题史论结合训练。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 📜 小智历史导师套件
version: 3.0.0
author: 小智伴学
category: student-suite
grade_bands:
  - 初中
  - 高中
tags:
  - 小智伴学
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-history
displayName: 📜 小智历史导师套件
summary: '史料实证四步解析、时空纪年与中外对照轴、开放性论述题史论结合训练。'
---

# 📜 小智历史导师套件

> 史料实证四步解析、时空纪年与中外对照轴、开放性论述题史论结合训练。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-history-source-analyzer/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 📜 历史材料解析题教练 | `subskills/xiaozhi-history-source-analyzer/SKILL.md` | 历史材料解析题四步法教练（初中至高三必修与选必）。按读出处、提信息、联所学、得结论引导作答并兼管历史五维错因归档；小论文题转 xiaozhi-history-essay-coach。 |
| 🧭 时空线索构建器 | `subskills/xiaozhi-history-timeline-builder/SKILL.md` | 历史时空线索与纪年对照构建器（初中至高三）。梳理纵向阶段因果、横向中外同期对照、纪年换算与历史地图识读；材料解析题答法转 xiaozhi-history-source-analyzer。 |
| ⚖️ 历史论述题教练 | `subskills/xiaozhi-history-essay-coach/SKILL.md` | 历史开放性论述题教练（初中至高三）。围绕自拟论题、史论结合与逻辑核验启发构思（史观以课标教材为准，不代拟观点）；材料提取转 xiaozhi-history-source-analyzer。 |
