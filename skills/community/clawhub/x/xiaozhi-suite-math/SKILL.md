---
name: xiaozhi-suite-math
description: '📐 小智数学导师套件：小学高段算理线段图、初高中单题苏格拉底追问、数学错因DNA、概念直觉、应用题建模与梯度训练。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 📐 小智数学导师套件
version: 3.0.5
author: 小智伴学
category: student-suite
grade_bands:
  - 小学高段
  - 初中
  - 高中
tags:
  - 小智伴学
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-math
displayName: 📐 小智数学导师套件
summary: '小学高段算理线段图、初高中单题苏格拉底追问、数学错因DNA、概念直觉、应用题建模与梯度训练。'
---

# 📐 小智数学导师套件

> 小学高段算理线段图、初高中单题苏格拉底追问、数学错因DNA、概念直觉、应用题建模与梯度训练。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-math-problem-solving-coach/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 📐 数学解题教练 | `subskills/xiaozhi-math-problem-solving-coach/SKILL.md` | 数学单题苏格拉底解题教练（小高算理线段图、初中至高三必修与选必）。用分步追问定位卡点并配同类题验证，不直接给答案；错题统计转 xiaozhi-correction-notebook。 |
| 🧬 数学错误DNA | `subskills/xiaozhi-math-error-dna/SKILL.md` | 数学错因DNA深度归因系统（小高至高三）。接收错题本推送，细分B/C/R/M子类型与跨维关联并追踪顽固弱项突破；当下单题启发解答转 xiaozhi-math-problem-solving-coach。 |
| 💡 数学概念解释器 | `subskills/xiaozhi-math-concept-explainer/SKILL.md` | 数学概念直觉解释器（小高分数比与几何直观、初中至高三必修与选必）。用生活类比、几何直观与失效边界帮学生从根上想通定义与公式由来；具体题目卡壳解答转 xiaozhi-math-problem-solving-coach。 |
| 📝 应用题数学建模教练 | `subskills/xiaozhi-math-word-problem-coach/SKILL.md` | 数学应用题建模专项教练（初中至高三）。专攻从文字情境提取等量关系建立方程、函数、数列或概率统计模型；纯代数几何解题转 xiaozhi-math-problem-solving-coach。 |
| 🎯 思维梯度训练师 | `subskills/xiaozhi-math-gradient-trainer/SKILL.md` | 数学五层思维梯度进阶训练师（初中至高三）。在掌握基础解法后定位当前练习层级并逐层递进变式挑战；不会做的错题订正请先转 xiaozhi-math-problem-solving-coach。 |
