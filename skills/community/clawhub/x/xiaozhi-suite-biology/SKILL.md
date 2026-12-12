---
name: xiaozhi-suite-biology
description: '🧬 小智生物导师套件：大概念网络建构、遗传概率推理、图表与材料题四看、实验对照设计与生物错因DNA。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 🧬 小智生物导师套件
version: 3.0.5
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
slug: xiaozhi-suite-biology
displayName: 🧬 小智生物导师套件
summary: '大概念网络建构、遗传概率推理、图表与材料题四看、实验对照设计与生物错因DNA。'
---

# 🧬 小智生物导师套件

> 大概念网络建构、遗传概率推理、图表与材料题四看、实验对照设计与生物错因DNA。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-biology-concept-network/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 🧬 生物错误DNA | `subskills/xiaozhi-biology-error-dna/SKILL.md` | 生物错因DNA六维归因系统（初中会考至高三必修与选必）。接收错题本推送按SC/SF/SG/SV/SE/SQ定位弱项；初次收录错题转 xiaozhi-correction-notebook，单题图表识读转 xiaozhi-biology-chart-reader。 |
| 🧩 遗传推理教练 | `subskills/xiaozhi-biology-genetics-coach/SKILL.md` | 生物遗传推理与分子复制四步教练（初二至高三）。专攻显隐性判别、伴性遗传（高中）概率、自由组合拆解与同位素标记DNA半保留复制计算；大概念网络梳理转 biology-concept-network。 |
| 🕸️ 生物概念网络构建器 | `subskills/xiaozhi-biology-concept-network/SKILL.md` | 生物大概念网络构建器（初中至高三）。按大概念→重要概念→次位概念与生命观念串联辨析易混概念（不做医疗诊断）；图表材料题转 xiaozhi-biology-chart-reader。 |
| 📊 生物图表与材料题教练 | `subskills/xiaozhi-biology-chart-reader/SKILL.md` | 生物图表与材料题四看教练（初中至高三）。引导看轴、看关键点、看趋势线并联系教材原理拆解光合呼吸、神经体液与生态图；遗传概率转 xiaozhi-biology-genetics-coach。 |
| 🌿 生物实验探究教练 | `subskills/xiaozhi-biology-inquiry-coach/SKILL.md` | 生物实验探究与课标活动教练（初中至高三53项活动）。严守实验安全红线，引导自变量/因变量/对照设计与结果推理；概念关系梳理转 xiaozhi-biology-concept-network。 |
