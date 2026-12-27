---
name: xiaozhi-suite-school-teaching
description: '中小学各科老师·试卷分析与分层作业总台：跨科教务总台：承接全科课后分层作业卡、一般课堂提问观察、已考完的各科期中期末试卷成绩与逐题CTT弱项分析（P/D/α与校内家长摘要）、道法/信技/班会或未指明学科教案、仅限语文与英语两科的综合整卷讲评课（单节作文讲评与历史地理试卷讲评转 humanities-lesson，数理化生期中期末试卷讲评转 stem-lesson！）、仅限物化生史地的整套单元卷/会考模拟卷双向细目表，以及除初高中生地会考/合格考外的所有学科期末跨周复习排期与高三等级考复习计划。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 中小学各科老师·试卷分析与分层作业总台
display_name_en: 'K12 School Teachers Exam Analytics & Homework Hub'
description_zh: '面向中小学校内班主任与各科教师：课后三层弹性分层作业设计、期中期末成绩逐题弱项统计、试卷双向细目表与期末跨周复习排期。'
description_en: 'School teacher hub for 3-tier differentiated homework, midterm/final exam item analytics, test specification blueprints, and review schedules.'
version: 3.0.18
author: 小智伴学
category: teacher-suite
examples_zh:
  - '围绕初中数学一次函数性质设计一份20分钟内完成的基础-巩固-拓展三层作业卡'
  - '根据我班期中考试逐题得分汇总，帮我定位高频失分知识点并草拟校内家长学情摘要'
  - '距离期末考还有15个教学日，帮我排一份兼顾基础过关与专题突破的复习进度表'
examples_en:
  - 'Design a 20-minute 3-tier differentiated homework sheet on Grade 8 linear functions.'
  - 'Analyze class midterm item scores to rank weak knowledge points and draft a parent briefing.'
  - 'Create a 15-day final exam review schedule balancing foundational mastery and thematic drills.'
grade_bands:
  - 小学中段
  - 小学高段
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - teacher
slug: xiaozhi-suite-school-teaching
displayName: 中小学各科老师·试卷分析与分层作业总台
summary: '面向中小学校内班主任与各科教师：课后三层弹性分层作业设计、期中期末成绩逐题弱项统计、试卷双向细目表与期末跨周复习排期。'
---

# 中小学各科老师·试卷分析与分层作业总台

> 跨科教务总台：承接全科课后分层作业卡、一般课堂提问观察、已考完的各科期中期末试卷成绩与逐题CTT弱项分析（P/D/α与校内家长摘要）、道法/信技/班会或未指明学科教案、仅限语文与英语两科的综合整卷讲评课（单节作文讲评与历史地理试卷讲评转 humanities-lesson，数理化生期中期末试卷讲评转 stem-lesson！）、仅限物化生史地的整套单元卷/会考模拟卷双向细目表，以及除初高中生地会考/合格考外的所有学科期末跨周复习排期与高三等级考复习计划。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-teach-lesson-planner/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 中小学各科老师·测评设计师 | `subskills/xiaozhi-teach-exam-designer/SKILL.md` | 双向细目表与试卷命题设计师（小中至高三）。对齐课标四级与学业质量水平设计诊断/形成/终结性测评蓝图与评分细则（严守统考保密）；初中起的数学卷、英语卷转对应学科测评技能，考后统计转 xiaozhi-teach-student-analyzer。 |
| 中小学各科老师·学情分析师 | `subskills/xiaozhi-teach-student-analyzer/SKILL.md` | 班级学情测量与弱项统计分析师（小中至高三）。基于各科逐题得分计算难度P、区分度D、信度α与顽固弱项并出授权家长摘要；组卷转 exam-designer，讲评备课转 lesson-planner，考前排期转 review-planner。 |
| 中小学各科老师·教案设计器 | `subskills/xiaozhi-teach-lesson-planner/SKILL.md` | 通用UbD逆向教案与语英整卷讲评设计器（小中至高三）。生成40/45分钟分段活动与分层任务卡（含信技/道法/班会及语英整卷讲评）；数理化生史地单节新授与讲评及语英新授转对应学科教案技能。 |
| 中小学各科老师·作业设计师 | `subskills/xiaozhi-teach-assignment-designer/SKILL.md` | 分层作业与批改量规设计师（小中至高三）。严守各学段作业时长红线，设计基础/巩固/拓展任务卡与预计用时；整卷双向细目表命题转 xiaozhi-teach-exam-designer。 |
| 中小学各科老师·课堂互动教练 | `subskills/xiaozhi-teach-classroom-coach/SKILL.md` | 课堂互动与分层提问链教练（小中至高三）。设计破冰追问、冷场救场、按班额换算的小组合作汇报与走班反馈方案；完整课时教案结构转 xiaozhi-teach-lesson-planner。 |
| 中小学各科老师·复习规划师 | `subskills/xiaozhi-teach-review-planner/SKILL.md` | 间隔检索与交叉复习排期师（小中至高三）。按考前倒推与1/3/7/14天回看排定跨周复习计划；单节备课转 lesson-planner，出题组卷转 assignment-designer 或 exam-designer，会考转 bio-geo-review-planner。 |
