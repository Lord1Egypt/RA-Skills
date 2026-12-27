---
name: xiaozhi-suite-stem-lesson
description: '中小学理科老师·数理化生课时教案专席：数学、物理、化学、生物四科专席套件：承接点名数理化生之一的单节45分钟新授课/复习课/跨学科主题课时教案、数理化生四科期中期末试卷讲评课、数学试卷双向细目表/学期测评规划/数学个人统计卡与数学错因、物理与化学实验器材分组/操作考及物理讲题、化学用语八级过关，以及仅限初高中生物地理会考与合格考的跨周复习排期；语英史地教学转 humanities-lesson，物化生出卷及全班CTT试卷分析转 school-teaching。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 中小学理科老师·数理化生课时教案专席
display_name_en: 'K12 STEM Teachers Lesson Planning Suite (Math/Physics/Chemistry/Biology)'
description_zh: '面向数学、物理、化学、生物及初中科学教师：新课标核心素养课时教案、数理化生试卷讲评课、数学细目表与错因、理化实验安全分组与生地会考规划。'
description_en: 'Competency-aligned STEM lesson plans, exam review lessons, math blueprints & error analysis, lab safety grouping, and biology/geography exam prep.'
version: 3.0.23
author: 小智伴学
category: teacher-suite
examples_zh:
  - '我是八年级物理/科学老师，帮我按新课标核心素养设计一节《浮力》探究式课时教案'
  - '我是高一数学老师，本次月考函数奇偶性综合题得分率38%，帮我设计一节试卷讲评课'
  - '我是九年级化学老师，帮我设计氧气制取分组实验的器材清单、操作考要点与三级安全规范'
examples_en:
  - 'As a Grade 8 Physics/Science teacher, design an inquiry-based 45-min lesson plan on Buoyancy.'
  - 'As a Grade 10 Math teacher, design a targeted exam review lesson on function parity (38% pass rate).'
  - 'As a Grade 9 Chemistry teacher, design lab grouping, apparatus checklist, and 3-tier safety rules for oxygen preparation.'
grade_bands:
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - teacher
slug: xiaozhi-suite-stem-lesson
displayName: 中小学理科老师·数理化生课时教案专席
summary: '面向数学、物理、化学、生物及初中科学教师：新课标核心素养课时教案、数理化生试卷讲评课、数学细目表与错因、理化实验安全分组与生地会考规划。'
---

# 中小学理科老师·数理化生课时教案专席

> 数学、物理、化学、生物四科专席套件：承接点名数理化生之一的单节45分钟新授课/复习课/跨学科主题课时教案、数理化生四科期中期末试卷讲评课、数学试卷双向细目表/学期测评规划/数学个人统计卡与数学错因、物理与化学实验器材分组/操作考及物理讲题、化学用语八级过关，以及仅限初高中生物地理会考与合格考的跨周复习排期；语英史地教学转 humanities-lesson，物化生出卷及全班CTT试卷分析转 school-teaching。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-teach-math-lesson-planner/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 初高中数学老师·数学教案设计 | `subskills/xiaozhi-teach-math-lesson-planner/SKILL.md` | 数学概念建构与变式教案设计器（初中至高三必修与选必）。对齐课标三会与六素养编排单节新授课、单元复习课与讲评课；跨周复习排期转 xiaozhi-teach-review-planner，数学组卷转 xiaozhi-teach-math-exam-designer。 |
| 初高中数学老师·班级错因分析 | `subskills/xiaozhi-teach-math-error-analyzer/SKILL.md` | 数学班级共性错因诊断与干预助手（初中至高三）。对错误率超30%题目抽样归类七类错因并给习惯训练方案；补救小测组卷转 xiaozhi-teach-math-exam-designer，整节讲评课编排转 xiaozhi-teach-math-lesson-planner。 |
| 初高中数学老师·数学测评设计 | `subskills/xiaozhi-teach-math-exam-designer/SKILL.md` | 数学双向细目表命题设计师（初中至高三必修与选必）。设计测评蓝图、梯度变式、题目返修与个人统计卡（严守统考保密）；考完的卷子算难度区分度转 xiaozhi-teach-student-analyzer，讲评课转 xiaozhi-teach-math-lesson-planner。 |
| 初高中物理与科学老师·物理教案设计 | `subskills/xiaozhi-teach-physics-lesson-planner/SKILL.md` | 物理核心素养与模型建构教案设计器（初中至高三必修与选必）。围绕物理观念编排单节概念课、规律课与讲评课；跨周复习排期转 xiaozhi-teach-review-planner，必做实验分组细节转 xiaozhi-teach-physics-experiment-coach。 |
| 初高中物理与科学老师·物理实验教学指导 | `subskills/xiaozhi-teach-physics-experiment-coach/SKILL.md` | 物理必做实验教学与数据处理指导（初高中各21个实验）。统筹演示/分组三笔账、安全定档、必做实验图像误差与错解讲法及操作考备考；理论课教案转 xiaozhi-teach-physics-lesson-planner。 |
| 初高中物理与科学老师·物理解题教学指导 | `subskills/xiaozhi-teach-physics-problem-guide/SKILL.md` | 物理理论计算题五步讲法与母题变式指导（初中至高三）。提供力学电磁理论题审题建模、一题多解与变式链讲法；必做实验误差讲法转 teach-physics-experiment-coach，纯解方程薄弱转 teach-math-lesson-planner。 |
| 初高中化学与科学老师·化学教案设计 | `subskills/xiaozhi-teach-chemistry-lesson-planner/SKILL.md` | 化学宏微符三重表征教案设计器（初中至高三必修与选必）。统筹化学单节新授课、单元整合及试卷讲评课；跨周复习排期转 xiaozhi-teach-review-planner，实验分组药品安全账转 xiaozhi-teach-chemistry-lab-guide。 |
| 初高中化学与科学老师·化学实验教学指导 | `subskills/xiaozhi-teach-chemistry-lab-guide/SKILL.md` | 化学必做实验教学与安全管理指导（初中8个+高中18个实验）。按safetyLevel定演示或分组、核算器材药品三笔账并组织实验操作考；化学用语训练转 xiaozhi-teach-chemistry-notation-drill。 |
| 初高中化学与科学老师·化学用语过关训练设计 | `subskills/xiaozhi-teach-chemistry-notation-drill/SKILL.md` | 班级化学用语八级过关训练设计师（初中至高三）。设计分段过关卡与错例间隔回看方案（严禁机械罚抄）；整节化学新授课与讲评课转 xiaozhi-teach-chemistry-lesson-planner。 |
| 初高中生物老师·生物教案设计 | `subskills/xiaozhi-teach-biology-lesson-planner/SKILL.md` | 生物核心素养与生命观念教案设计器（初中至高三必修与选必）。围绕细胞代谢、遗传稳态与生态探究实验安全定档编排单节新授与讲评课；生地会考与合格考跨周排期转 xiaozhi-teach-bio-geo-review-planner。 |
| 初高中生物地理老师·生地学业水平考试复习规划 | `subskills/xiaozhi-teach-bio-geo-review-planner/SKILL.md` | 生物地理会考与合格考跨周复习规划师。依据本地考试说明对齐课标考点与实验实践倒推排期；模拟组卷转 exam-designer，单节复习课转 biology-lesson-planner 或 geography-lesson-planner，等级考转 review-planner。 |
