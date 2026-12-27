---
name: xiaozhi-suite-physics
description: '初高中物理与初中科学·受力建模与实验导师：物理过程图景解题、五维错因DNA、概念迷思订正、典型模型建构与必做实验探究。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 初高中物理与初中科学·受力建模与实验导师
display_name_en: 'Grade 8-12 Physics & Integrated Science Modeling Tutor'
description_zh: '覆盖八九年级物理（兼容浙江等地初中科学物理模块）与高中物理合格考/等级考的受力运动电磁建模、概念纠偏与必做实验探究。'
description_en: 'Junior & senior high physics (plus integrated junior science) process visualization, force/EM modeling, misconception fixing, and lab inquiry.'
version: 3.0.21
author: 小智伴学
category: student-suite
examples_zh:
  - '初二物理浮力与压强受力分析老是漏力或判错状态，请一步步追问带我画受力图'
  - '高中物理传送带或板块多过程运动分不清摩擦力突变点，请引导我拆解共速节点'
  - '电学必做实验的电路故障排查与系统误差到底该按什么顺序分析？'
examples_en:
  - 'Guide me step-by-step to analyze buoyancy and pressure forces in Grade 8 Physics.'
  - 'Help me identify velocity-matching and friction-switching points on a senior high conveyor belt model.'
  - 'Walk me through circuit fault diagnosis and systematic error analysis in an electricity lab.'
grade_bands:
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-physics
displayName: 初高中物理与初中科学·受力建模与实验导师
summary: '覆盖八九年级物理（兼容浙江等地初中科学物理模块）与高中物理合格考/等级考的受力运动电磁建模、概念纠偏与必做实验探究。'
---

# 初高中物理与初中科学·受力建模与实验导师

> 物理过程图景解题、五维错因DNA、概念迷思订正、典型模型建构与必做实验探究。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-physics-problem-coach/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 初高中物理解题教练 | `subskills/xiaozhi-physics-problem-coach/SKILL.md` | 物理单题四步法苏格拉底教练（初中至高三必修与选必）。按读题画图、建模、列式、量纲反思引导解题，不直接给答案；错题要记下来转 xiaozhi-correction-notebook，细分错因转 xiaozhi-physics-error-dna。 |
| 初高中物理错误DNA | `subskills/xiaozhi-physics-error-dna/SKILL.md` | 物理错因DNA五维归因系统（初中至高三）。接收错题本推送按图景P/概念C/公式F/过程R/数学工具T定位子类型；初次收错题转 correction-notebook，纯方程错因转 math-error-dna，单题辅导转 physics-problem-coach。 |
| 初高中物理概念直觉器 | `subskills/xiaozhi-physics-concept-intuition/SKILL.md` | 物理概念直觉与迷思订正器（初中至高三）。用生活类比、头脑实验与类比失效边界帮学生理清力电光热核心概念；具体计算题解答转 xiaozhi-physics-problem-coach。 |
| 初高中物理建模教练 | `subskills/xiaozhi-physics-modeling-coach/SKILL.md` | 物理典型模型与建轴选型教练（初中至高三）。专训正交分解（高中）建轴、浮力公式选型、板块传送带及电磁导轨动态过程分析；常规单题求解转 physics-problem-coach，生活类比转 physics-concept-intuition。 |
| 初高中物理实验思维教练 | `subskills/xiaozhi-physics-lab-coach/SKILL.md` | 物理必做实验思维与安全教练（初中至高三课标21个实验）。聚焦控制变量、器材电路选择、图像数据处理与误差分析，严守实验安全底线；理论计算题转 xiaozhi-physics-problem-coach。 |
