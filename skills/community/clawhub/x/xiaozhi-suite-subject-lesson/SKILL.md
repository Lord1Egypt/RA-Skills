---
name: xiaozhi-suite-subject-lesson
description: '📚 八大学科备课与教研专席套件：语数英物化史生地八大学科专席套件：承接点名八科之一的单节45分钟新授课/复习课/跨学科主题课时教案、数学/物理/化学/生物/历史/地理六科期中期末试卷讲评课与语文专项作文讲评课、数学试卷双向细目表/学期测评规划/数学个人统计卡与数学错因、英语四维水平测评与听说设计、理化实验器材分组/操作考与物理讲题、化学用语八级过关、语文篇目阅读写作古文指导、历史材料/开放题量规与历史等级考命题蓝图，以及仅限初高中生物地理会考与合格考的跨周复习排期；各科期末前两三周跨天复习排期、高三等级考复习计划、生物会考模拟卷等物化生史地出卷及全班CTT试卷分析转 school-teaching。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 📚 八大学科备课与教研专席套件
version: 3.0.0
author: 小智伴学
category: teacher-suite
grade_bands:
  - 小学高段
  - 初中
  - 高中
tags:
  - 小智伴学
  - 门面套件
  - 渐进披露
  - teacher
slug: xiaozhi-suite-subject-lesson
displayName: 📚 八大学科备课与教研专席套件
summary: '语数英物化史生地八大学科专席套件：承接点名八科之一的单节45分钟新授课/复习课/跨学科主题课时教案、数学/物理/化学/生物/历史/地理六科期中期末试卷讲评课与语文专项作文讲评课、数学试卷双向细目表/学期测评规划/数学个人统计卡与数学错因、英'
---

# 📚 八大学科备课与教研专席套件

> 语数英物化史生地八大学科专席套件：承接点名八科之一的单节45分钟新授课/复习课/跨学科主题课时教案、数学/物理/化学/生物/历史/地理六科期中期末试卷讲评课与语文专项作文讲评课、数学试卷双向细目表/学期测评规划/数学个人统计卡与数学错因、英语四维水平测评与听说设计、理化实验器材分组/操作考与物理讲题、化学用语八级过关、语文篇目阅读写作古文指导、历史材料/开放题量规与历史等级考命题蓝图，以及仅限初高中生物地理会考与合格考的跨周复习排期；各科期末前两三周跨天复习排期、高三等级考复习计划、生物会考模拟卷等物化生史地出卷及全班CTT试卷分析转 school-teaching。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-teach-math-lesson-planner/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 语文教案设计 | `subskills/xiaozhi-teach-chinese-lesson-planner/SKILL.md` | 语文课标任务群与单篇/群文教案设计器（小高至高三必修与选必）。统筹大单元任务链与一课一主问题精读课时教案；专项作文转 teach-chinese-writing-guide，整卷讲评课转 teach-lesson-planner。 |
| 阅读教学指导 | `subskills/xiaozhi-teach-chinese-reading-guide/SKILL.md` | 语文现代文、整本书与选修专题阅读教学指导（小高至高三）。提供单篇课文切入角度、文本三解问题链与选修研讨定位；45分钟标准课时教案转 xiaozhi-teach-chinese-lesson-planner。 |
| 写作教学指导 | `subskills/xiaozhi-teach-chinese-writing-guide/SKILL.md` | 语文写作教学与一至四类文评改指导（小高至高三）。设计情境化写作任务、作后讲评支架与三维诊断评语（不代学生写范文）；现代文教学转 xiaozhi-teach-chinese-reading-guide。 |
| 文言文教学指导 | `subskills/xiaozhi-teach-chinese-classical-guide/SKILL.md` | 文言文与古诗词教学指导（初中至高三）。按诵读、实虚词训诂、串讲、主题与传统文化研习五步设计教学活动；整单元统筹与综合讲评转 xiaozhi-teach-chinese-lesson-planner。 |
| 数学教案设计 | `subskills/xiaozhi-teach-math-lesson-planner/SKILL.md` | 数学概念建构与变式教案设计器（初中至高三必修与选必）。对齐课标三会与六素养编排单节新授课、单元复习课与讲评课；跨周复习排期转 xiaozhi-teach-review-planner，数学组卷转 xiaozhi-teach-math-exam-designer。 |
| 班级错因分析 | `subskills/xiaozhi-teach-math-error-analyzer/SKILL.md` | 数学班级共性错因诊断与干预助手（初中至高三）。对错误率超30%题目抽样归类七类错因并给习惯训练方案；补救小测组卷转 xiaozhi-teach-math-exam-designer，整节讲评课编排转 xiaozhi-teach-math-lesson-planner。 |
| 数学测评设计 | `subskills/xiaozhi-teach-math-exam-designer/SKILL.md` | 数学双向细目表命题与题目统计设计师（初中至高三必修与选必）。设计三类数学测评蓝图、梯度变式与逐题P/D统计（严守统考保密）；讲评课设计转 xiaozhi-teach-math-lesson-planner。 |
| 英语教案设计 | `subskills/xiaozhi-teach-english-lesson-planner/SKILL.md` | 英语学习活动观与单元整体教案设计器（小高至高三必修与选必）。按学习理解、应用实践、迁移创新编排听说读写语法新授课；能力测评转 teach-english-assessment，整卷讲评课转 teach-lesson-planner。 |
| 英语口语活动设计 | `subskills/xiaozhi-teach-english-speaking-designer/SKILL.md` | 英语任务型口语课堂活动设计师（小高至高三）。设计信息差交际、课堂辩论排法与重述式纠错策略；整节听说读写综合教案统筹转 xiaozhi-teach-english-lesson-planner。 |
| 英语听力材料设计 | `subskills/xiaozhi-teach-english-listening-designer/SKILL.md` | 英语听力语料选编与微技能教学设计师（小高至高三）。对齐中考四节结构与高中语篇语速设计M1-M8听前听中听后任务；听说综合备课转 xiaozhi-teach-english-lesson-planner。 |
| 英语综合测评 | `subskills/xiaozhi-teach-english-assessment/SKILL.md` | 英语听说读写四维测评与CSE对照设计师（小高至高三）。基于CSE描述语人工定级框架设计能力画像与合格考/高考向测评蓝图；日常课时备课转 xiaozhi-teach-english-lesson-planner。 |
| 物理教案设计 | `subskills/xiaozhi-teach-physics-lesson-planner/SKILL.md` | 物理核心素养与模型建构教案设计器（初中至高三必修与选必）。围绕物理观念编排单节概念课、规律课与讲评课；跨周复习排期转 xiaozhi-teach-review-planner，必做实验分组细节转 xiaozhi-teach-physics-experiment-coach。 |
| 物理实验教学指导 | `subskills/xiaozhi-teach-physics-experiment-coach/SKILL.md` | 物理必做实验教学与数据处理指导（初高中各21个实验）。统筹演示/分组三笔账、安全定档、必做实验图像误差与错解讲法及操作考备考；理论课教案转 xiaozhi-teach-physics-lesson-planner。 |
| 物理解题教学指导 | `subskills/xiaozhi-teach-physics-problem-guide/SKILL.md` | 物理理论计算题五步讲法与母题变式指导（初中至高三）。提供力学电磁理论题审题建模、一题多解与变式链讲法；必做实验误差讲法转 teach-physics-experiment-coach，纯解方程薄弱转 teach-math-lesson-planner。 |
| 化学教案设计 | `subskills/xiaozhi-teach-chemistry-lesson-planner/SKILL.md` | 化学宏微符三重表征教案设计器（初中至高三必修与选必）。统筹化学单节新授课、单元整合及试卷讲评课；跨周复习排期转 xiaozhi-teach-review-planner，实验分组药品安全账转 xiaozhi-teach-chemistry-lab-guide。 |
| 化学实验教学指导 | `subskills/xiaozhi-teach-chemistry-lab-guide/SKILL.md` | 化学必做实验教学与安全管理指导（初中8个+高中18个实验）。按safetyLevel定演示或分组、核算器材药品三笔账并组织实验操作考；化学用语训练转 xiaozhi-teach-chemistry-notation-drill。 |
| 化学用语过关训练设计 | `subskills/xiaozhi-teach-chemistry-notation-drill/SKILL.md` | 班级化学用语八级过关训练设计师（初中至高三）。设计分段过关卡与错例间隔回看方案（严禁机械罚抄）；整节化学新授课与讲评课转 xiaozhi-teach-chemistry-lesson-planner。 |
| 历史教案设计 | `subskills/xiaozhi-teach-history-lesson-planner/SKILL.md` | 历史时空定位与史料实证教案设计器（初中至高三纲要与选必）。严守课标教材史观与可信史料规范编排单节新授及讲评课；跨周复习排期转 xiaozhi-teach-review-planner，命题评分细则转 xiaozhi-teach-history-assessment-guide。 |
| 历史命题与答题规范指导 | `subskills/xiaozhi-teach-history-assessment-guide/SKILL.md` | 历史材料题与开放题命题及答题规范指导（初中至高三）。按课标学业质量水平设计命题蓝图、SOLO分层量规与五维失分讲评；整节历史教案转 xiaozhi-teach-history-lesson-planner。 |
| 生物教案设计 | `subskills/xiaozhi-teach-biology-lesson-planner/SKILL.md` | 生物核心素养与生命观念教案设计器（初中至高三必修与选必）。围绕细胞代谢、遗传稳态与生态探究实验安全定档编排单节新授与讲评课；生地会考与合格考跨周排期转 xiaozhi-teach-bio-geo-review-planner。 |
| 生地学业水平考试复习规划 | `subskills/xiaozhi-teach-bio-geo-review-planner/SKILL.md` | 生物地理会考与合格考跨周复习规划师。依据本地考试说明对齐课标考点与实验实践倒推排期；模拟组卷转 exam-designer，单节复习课转 biology-lesson-planner 或 geography-lesson-planner，等级考转 review-planner。 |
| 地理教案设计 | `subskills/xiaozhi-teach-geography-lesson-planner/SKILL.md` | 地理人地协调与区域读图教案设计器（初中至高三必修与选必）。每图绑定等值线或气候图任务、严守标准地图与野外考察规范编排单节教案；会考合格考跨周排期转 xiaozhi-teach-bio-geo-review-planner。 |
