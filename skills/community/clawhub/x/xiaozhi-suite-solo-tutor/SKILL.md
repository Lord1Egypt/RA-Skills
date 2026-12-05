---
name: xiaozhi-suite-solo-tutor
description: '💼 独立教师一对一/小班工作台套件：独立教师一对一与合规小班全链路工作台：试听建档销档、合规排调课、5分钟课后记录与待确认课消、一对一学员练习跟进与28天顽固错因计数、低焦虑家校沟通、阶段续课报告、私教讲义题库版权管理与今日待办/逾期风险只读看板；校内班级教案、整卷组卷与全班学情统计转 school-teaching 或 subject-lesson。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 💼 独立教师一对一/小班工作台套件
version: 3.0.0
author: 小智伴学
category: teacher-suite
grade_bands:
  - 小学中段
  - 小学高段
  - 初中
  - 高中
tags:
  - 小智伴学
  - 门面套件
  - 渐进披露
  - teacher
slug: xiaozhi-suite-solo-tutor
displayName: 💼 独立教师一对一/小班工作台套件
summary: '独立教师一对一与合规小班全链路工作台：试听建档销档、合规排调课、5分钟课后记录与待确认课消、一对一学员练习跟进与28天顽固错因计数、低焦虑家校沟通、阶段续课报告、私教讲义题库版权管理与今日待办/逾期风险只读看板；'
---

# 💼 独立教师一对一/小班工作台套件

> 独立教师一对一与合规小班全链路工作台：试听建档销档、合规排调课、5分钟课后记录与待确认课消、一对一学员练习跟进与28天顽固错因计数、低焦虑家校沟通、阶段续课报告、私教讲义题库版权管理与今日待办/逾期风险只读看板；校内班级教案、整卷组卷与全班学情统计转 school-teaching 或 subject-lesson。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-teach-solo-dashboard/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 试听与学员建档 | `subskills/xiaozhi-teach-student-intake/SKILL.md` | 独立教师试听诊断与最小化建档助手。设计30/60/90分钟试讲诊断流程并建立化名学员卡（不收集住址证件与联系方式）；正式排课消课转 xiaozhi-teach-schedule-manager。 |
| 课后记录助手 | `subskills/xiaozhi-teach-lesson-log/SKILL.md` | 独立教师5分钟课后结构化记录助手。快速沉淀本节知识点掌握度、课堂反应与待确认课时扣减条目；课后练习追踪与顽固错因计数转 xiaozhi-teach-homework-tracker。 |
| 家长沟通助手 | `subskills/xiaozhi-teach-parent-communication/SKILL.md` | 独立教师低焦虑家长沟通助手。按四类场景起草有证据、不承诺提分的辅导反馈（情绪须核对单独授权，危机立即转介）；阶段报告转 renewal-report，校内班级考试反馈转 xiaozhi-teach-student-analyzer。 |
| 作业跟进管家 | `subskills/xiaozhi-teach-homework-tracker/SKILL.md` | 独立教师练习跟进与错因计数管家。追踪练习完成状态、按通用四维归类错因并维护独立教师工作区28天顽固计数；讲义题库检索转 xiaozhi-teach-resource-library。 |
| 排课与课时管理 | `subskills/xiaozhi-teach-schedule-manager/SKILL.md` | 独立教师合规排课、调补课与课时包登记管家。检测时段冲突、登记新购课时包与补课候选（严守校外培训时段与收费跨度规范）；上完单节课扣课时与课后记录转 xiaozhi-teach-lesson-log。 |
| 阶段报告与续课助手 | `subskills/xiaozhi-teach-renewal-report/SKILL.md` | 独立教师证据型阶段报告助手。在课时50%/70%节点基于真实掌握证据生成三段式成长报告供家长自主决策（无话术施压与违规促销）；日常沟通转 parent-communication，建档与退费销档转 xiaozhi-teach-student-intake。 |
| 教学资源复用库 | `subskills/xiaozhi-teach-resource-library/SKILL.md` | 独立教师教学资源复用库管家。按知识点与题型索引讲义、变式题与讲评策略，执行AI出题验算标记与四档版权分类（真题仅存索引）；单节备课转 xiaozhi-teach-lesson-planner，组卷转 xiaozhi-teach-exam-designer。 |
| 独立教师工作台 | `subskills/xiaozhi-teach-solo-dashboard/SKILL.md` | 独立教师只读日工作台（一对一/小班合规辅导）。聚合今日课表、待跟进作业、课时预警与沟通待办，不改写底层台账；排调课转 schedule-manager，发家校消息转 xiaozhi-teach-parent-communication。 |
