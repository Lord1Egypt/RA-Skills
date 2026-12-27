---
name: xiaozhi-suite-humanities-lesson
description: '中小学文科老师·语英史地课时教案专席：语文、英语、历史、地理四科专席套件：承接点名语英史地之一的单节45分钟新授课/复习课/跨学科主题课时教案、历史与地理期中期末试卷讲评课与语文专项作文讲评课、语文篇目阅读写作古文指导、英语单元测评细目表/四维水平测评与听说活动设计、历史材料/开放题量规与历史等级考命题蓝图；数理化生教学与初高中生地会考跨周复习转 stem-lesson，全科期末跨周复习、史地出卷及全班CTT试卷分析转 school-teaching。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 中小学文科老师·语英史地课时教案专席
display_name_en: 'K12 Humanities Teachers Lesson Planning Suite (Chinese/English/History/Geography)'
description_zh: '面向语文、英语、历史、地理教师：新课标任务群与英语学习活动观课时教案、作文/史地试卷讲评课、阅读古文指导、英语听说测评与历史命题量规。'
description_en: 'Competency-aligned lesson plans, essay & exam review lessons, reading/classical guides, English speaking/listening assessment, and history rubrics.'
version: 3.0.19
author: 小智伴学
category: teacher-suite
examples_zh:
  - '我是高中英语老师，按英语学习活动观为一篇必修阅读语篇设计三层递进课堂活动'
  - '我是初三语文老师，围绕议论文分论点展开设计一节45分钟作文升格讲评课'
  - '我是高二历史老师，帮我设计一节材料实证主题新授课教案并附开放题评分量规'
examples_en:
  - 'As a senior high English teacher, design a 3-stage reading lesson under the English Learning Activity View.'
  - 'As a Grade 9 Chinese teacher, design a 45-min argumentative essay revision workshop.'
  - 'As a Grade 11 History teacher, design a primary-source inquiry lesson plan with an open-essay rubric.'
grade_bands:
  - 小学高段
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - teacher
slug: xiaozhi-suite-humanities-lesson
displayName: 中小学文科老师·语英史地课时教案专席
summary: '面向语文、英语、历史、地理教师：新课标任务群与英语学习活动观课时教案、作文/史地试卷讲评课、阅读古文指导、英语听说测评与历史命题量规。'
---

# 中小学文科老师·语英史地课时教案专席

> 语文、英语、历史、地理四科专席套件：承接点名语英史地之一的单节45分钟新授课/复习课/跨学科主题课时教案、历史与地理期中期末试卷讲评课与语文专项作文讲评课、语文篇目阅读写作古文指导、英语单元测评细目表/四维水平测评与听说活动设计、历史材料/开放题量规与历史等级考命题蓝图；数理化生教学与初高中生地会考跨周复习转 stem-lesson，全科期末跨周复习、史地出卷及全班CTT试卷分析转 school-teaching。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-teach-chinese-lesson-planner/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 中小学语文老师·语文教案设计 | `subskills/xiaozhi-teach-chinese-lesson-planner/SKILL.md` | 语文课标任务群与单篇/群文教案设计器（小高至高三必修与选必）。统筹大单元任务链与一课一主问题精读课时教案；专项作文转 teach-chinese-writing-guide，整卷讲评课转 teach-lesson-planner。 |
| 中小学语文老师·阅读教学指导 | `subskills/xiaozhi-teach-chinese-reading-guide/SKILL.md` | 语文现代文、整本书与选修专题阅读教学指导（小高至高三）。提供单篇课文切入角度、文本三解问题链与选修研讨定位；45分钟标准课时教案转 xiaozhi-teach-chinese-lesson-planner。 |
| 中小学语文老师·写作教学指导 | `subskills/xiaozhi-teach-chinese-writing-guide/SKILL.md` | 语文写作教学与一至四类文评改指导（小高至高三）。设计情境化写作任务、作后讲评支架与三维诊断评语（不代学生写范文）；现代文教学转 xiaozhi-teach-chinese-reading-guide。 |
| 中小学语文老师·文言文教学指导 | `subskills/xiaozhi-teach-chinese-classical-guide/SKILL.md` | 文言文与古诗词教学指导（初中至高三）。按诵读、实虚词训诂、串讲、主题与传统文化研习五步设计教学活动；整单元统筹转 xiaozhi-teach-chinese-lesson-planner，整卷讲评转 xiaozhi-teach-lesson-planner。 |
| 中小学英语老师·英语教案设计 | `subskills/xiaozhi-teach-english-lesson-planner/SKILL.md` | 英语学习活动观与单元整体教案设计器（小高至高三必修与选必）。按学习理解、应用实践、迁移创新编排听说读写语法新授课；能力测评转 teach-english-assessment，整卷讲评课转 teach-lesson-planner。 |
| 中小学英语老师·英语口语活动设计 | `subskills/xiaozhi-teach-english-speaking-designer/SKILL.md` | 英语任务型口语课堂活动设计师（小高至高三）。设计信息差交际、课堂辩论排法与重述式纠错策略；整节听说读写综合教案统筹转 xiaozhi-teach-english-lesson-planner。 |
| 中小学英语老师·英语听力材料设计 | `subskills/xiaozhi-teach-english-listening-designer/SKILL.md` | 英语听力语料选编与微技能教学设计师（小高至高三）。对齐中考四节结构与高中语篇语速设计M1-M8听前听中听后任务；听说综合备课转 xiaozhi-teach-english-lesson-planner。 |
| 中小学英语老师·英语综合测评 | `subskills/xiaozhi-teach-english-assessment/SKILL.md` | 英语听说读写四维测评与CSE对照设计师（小高至高三）。设计单元测评细目表、能力画像与合格考/高考向测评蓝图，按CSE描述语人工定级；日常课时备课转 xiaozhi-teach-english-lesson-planner。 |
| 初高中历史老师·历史教案设计 | `subskills/xiaozhi-teach-history-lesson-planner/SKILL.md` | 历史时空定位与史料实证教案设计器（初中至高三纲要与选必）。严守课标教材史观与可信史料规范编排单节新授及讲评课；跨周复习排期转 xiaozhi-teach-review-planner，命题评分细则转 xiaozhi-teach-history-assessment-guide。 |
| 初高中历史老师·历史命题与答题规范指导 | `subskills/xiaozhi-teach-history-assessment-guide/SKILL.md` | 历史材料题与开放题命题及答题规范指导（初中至高三）。按课标学业质量水平设计命题蓝图、SOLO分层量规与五维失分讲评；整节历史教案转 xiaozhi-teach-history-lesson-planner。 |
| 初高中地理老师·地理教案设计 | `subskills/xiaozhi-teach-geography-lesson-planner/SKILL.md` | 地理人地协调与区域读图教案设计器（初中至高三必修与选必）。每图绑定等值线或气候图任务、严守标准地图与野外考察规范编排单节教案；会考合格考跨周排期转 xiaozhi-teach-bio-geo-review-planner。 |
