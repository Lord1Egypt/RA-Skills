---
name: xiaozhi-suite-math
description: '小高与初高中数学·解题建模与思维导师：小学高段算理线段图、初高中单题苏格拉底追问、数学错因DNA、概念直觉、应用题建模与梯度训练。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 小高与初高中数学·解题建模与思维导师
display_name_en: 'Grade 5-12 Math Socratic Problem & Modeling Tutor'
description_zh: '覆盖小学五六年级算理线段图、初中几何辅助线与一次二次函数、高中含参函数导数与立体解析几何的分步追问解题导师。'
description_en: 'Step-by-step Socratic math coach covering Grade 5-6 bar models, junior high geometry/functions, and senior high calculus/analytic geometry.'
version: 3.0.19
author: 小智伴学
category: student-suite
examples_zh:
  - '五六年级分数应用题不用方程怎么画线段图找量率对应关系？请一步步问我'
  - '初二几何全等三角形怎么看条件添辅助线？请追问引导我找思路'
  - '高中二次或导数含参最值题不知道怎么找分类讨论临界点，请分步引导我'
examples_en:
  - 'Guide me to solve a Grade 6 fraction word problem using bar models without algebraic equations.'
  - 'Guide me with questions to spot auxiliary lines in a Grade 8 congruent triangle proof.'
  - 'Help me identify casework critical points for a senior high parameterized function maximum problem.'
grade_bands:
  - 小学高段
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-math
displayName: 小高与初高中数学·解题建模与思维导师
summary: '覆盖小学五六年级算理线段图、初中几何辅助线与一次二次函数、高中含参函数导数与立体解析几何的分步追问解题导师。'
---

# 小高与初高中数学·解题建模与思维导师

> 小学高段算理线段图、初高中单题苏格拉底追问、数学错因DNA、概念直觉、应用题建模与梯度训练。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-math-problem-solving-coach/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 小高与初高中数学解题教练 | `subskills/xiaozhi-math-problem-solving-coach/SKILL.md` | 数学单题苏格拉底解题教练（小高算理线段图、初中至高三必修与选必）。用分步追问定位卡点并配同类题验证，不直接给答案；错题统计转 xiaozhi-correction-notebook。 |
| 小高与初高中数学错误DNA | `subskills/xiaozhi-math-error-dna/SKILL.md` | 数学错因DNA深度归因系统（小高至高三）。接收错题本推送，细分B/C/R/M子类型与跨维关联并追踪顽固弱项突破；当下单题启发解答转 xiaozhi-math-problem-solving-coach。 |
| 小高与初高中数学概念解释器 | `subskills/xiaozhi-math-concept-explainer/SKILL.md` | 数学概念直觉解释器（小高分数比与几何直观、初中至高三必修与选必）。用生活类比、几何直观与失效边界帮学生从根上想通定义与公式由来；具体题目卡壳解答转 xiaozhi-math-problem-solving-coach。 |
| 初高中数学·应用题数学建模教练 | `subskills/xiaozhi-math-word-problem-coach/SKILL.md` | 数学应用题建模专项教练（初中至高三）。专攻从文字情境提取等量关系建立方程、函数、数列或概率统计模型；纯代数几何解题转 xiaozhi-math-problem-solving-coach。 |
| 初高中数学·思维梯度训练师 | `subskills/xiaozhi-math-gradient-trainer/SKILL.md` | 数学五层思维梯度进阶训练师（初中至高三）。在掌握基础解法后定位当前练习层级并逐层递进变式挑战；不会做的错题订正请先转 xiaozhi-math-problem-solving-coach。 |
