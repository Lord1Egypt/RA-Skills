---
name: xiaozhi-suite-physics
description: '🧲 小智物理导师套件：物理过程图景解题、五维错因DNA、概念迷思订正、典型模型建构与必做实验探究。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 🧲 小智物理导师套件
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
slug: xiaozhi-suite-physics
displayName: 🧲 小智物理导师套件
summary: '物理过程图景解题、五维错因DNA、概念迷思订正、典型模型建构与必做实验探究。'
---

# 🧲 小智物理导师套件

> 物理过程图景解题、五维错因DNA、概念迷思订正、典型模型建构与必做实验探究。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-physics-problem-coach/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 🧲 物理解题教练 | `subskills/xiaozhi-physics-problem-coach/SKILL.md` | 物理单题四步法苏格拉底教练（初中至高三必修与选必）。按读题画图、建模、列式、量纲反思引导解题，不直接给答案；错因档案分析转 xiaozhi-physics-error-dna。 |
| 🧬 物理错误DNA | `subskills/xiaozhi-physics-error-dna/SKILL.md` | 物理错因DNA五维归因系统（初中至高三）。接收错题本推送按图景P/概念C/公式F/过程R/数学工具T定位子类型；初次收错题转 correction-notebook，纯方程错因转 math-error-dna，单题辅导转 physics-problem-coach。 |
| 💡 物理概念直觉器 | `subskills/xiaozhi-physics-concept-intuition/SKILL.md` | 物理概念直觉与迷思订正器（初中至高三）。用生活类比、头脑实验与类比失效边界帮学生理清力电光热核心概念；具体计算题解答转 xiaozhi-physics-problem-coach。 |
| 📐 物理建模教练 | `subskills/xiaozhi-physics-modeling-coach/SKILL.md` | 物理典型模型与建轴选型教练（初中至高三）。专训正交分解（高中）建轴、浮力公式选型、板块传送带及电磁导轨动态过程分析；常规单题求解转 physics-problem-coach，生活类比转 physics-concept-intuition。 |
| 🔬 物理实验思维教练 | `subskills/xiaozhi-physics-lab-coach/SKILL.md` | 物理必做实验思维与安全教练（初中至高三课标21个实验）。聚焦控制变量、器材电路选择、图像数据处理与误差分析，严守实验安全底线；理论计算题转 xiaozhi-physics-problem-coach。 |
