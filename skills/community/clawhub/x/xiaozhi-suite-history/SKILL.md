---
name: xiaozhi-suite-history
description: '初高中历史·材料解析与论述题导师：史料实证四步解析、时空纪年与中外对照轴、开放性论述题史论结合训练；做错的题第一次要记下来，归全科伴学总台。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 初高中历史·材料解析与论述题导师
display_name_en: 'Grade 7-12 History Source Analysis & Essay Tutor'
description_zh: '覆盖初中历史中考与高中历史合格考/等级考的史料四步提取、古今中外时空对照轴建构，以及开放性历史小论文拟题与史论结合训练。'
description_en: 'Junior & senior high history primary source 4-step analyzer, cross-civilization timeline builder, and open-ended historical essay coach.'
version: 3.0.15
author: 小智伴学
category: student-suite
examples_zh:
  - '初中历史材料解析题总是照抄原文不得分，请引导我提炼转化为规范历史术语'
  - '高中开放性历史论述题『自拟论题并阐述』怎么立论并匹配多时段史实？'
  - '帮我把中国近代化探索与同时期世界工业文明演进放到同一条时空轴上梳理'
examples_en:
  - 'Guide me to summarize raw historical excerpts into standard junior high exam terminology.'
  - 'Help me formulate a thesis and select multi-period evidence for a senior high open history essay.'
  - 'Guide me to construct a synchronized timeline of modern Chinese and world industrial history.'
grade_bands:
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-history
displayName: 初高中历史·材料解析与论述题导师
summary: '覆盖初中历史中考与高中历史合格考/等级考的史料四步提取、古今中外时空对照轴建构，以及开放性历史小论文拟题与史论结合训练。'
---

# 初高中历史·材料解析与论述题导师

> 史料实证四步解析、时空纪年与中外对照轴、开放性论述题史论结合训练；做错的题第一次要记下来，归全科伴学总台。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-history-source-analyzer/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 初高中历史材料解析题教练 | `subskills/xiaozhi-history-source-analyzer/SKILL.md` | 历史材料解析题四步法教练（初中至高三必修与选必）。按读出处、提信息、联所学、得结论引导作答，点出历史五维错因；错题要记下来转 xiaozhi-correction-notebook，小论文题转 xiaozhi-history-essay-coach。 |
| 初高中历史·时空线索构建器 | `subskills/xiaozhi-history-timeline-builder/SKILL.md` | 历史时空线索与纪年对照构建器（初中至高三）。梳理纵向阶段因果、横向中外同期对照、纪年换算与历史地图识读；材料解析题答法转 xiaozhi-history-source-analyzer。 |
| 初高中历史论述题教练 | `subskills/xiaozhi-history-essay-coach/SKILL.md` | 历史开放性论述题教练（初中至高三）。围绕自拟论题、史论结合与逻辑核验启发构思（史观以课标教材为准，不代拟观点）；材料提取转 xiaozhi-history-source-analyzer。 |
