---
name: xiaozhi-suite-hub
description: '小高与初高中·全科错题本与学习计划总台：承接“这道题/此事该找谁”跨学科分流咨询与全景月报、各科错题初次“帮我记下来”或按错题本四维定位（未派发交接前统一归总台）、学习DNA档案、康奈尔笔记提炼与检索、费曼检验、周复盘、整章考前复习计划与30天计划、提醒、番茄钟、8周兴趣探索、中考后准高一选科/开课咨询与初高衔接补地基及初中开卷方法；单科具体题目作答或好词佳句写作素材收藏进对应学科套件。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 小高与初高中·全科错题本与学习计划总台
display_name_en: 'Grade 5-12 Error Notebook, Feynman & Study Plan Hub'
description_zh: '面向小学高段及初高中生的全科错题四维归因、费曼学习法检验、康奈尔笔记整理、复习计划、专注番茄钟与初高衔接总台。'
description_en: 'All-subject 4D error notebook, Feynman check, Cornell notes, review planner, Pomodoro focus, and junior-to-senior bridge hub for Grades 5-12.'
version: 3.0.26
author: 小智伴学
category: student-suite
examples_zh:
  - '这道题我做错了，帮我按四维错因法定位根因并出1道同学段变式题'
  - '我刚学完一个新概念，想讲给你听，请用费曼学习法检验我是否真懂'
  - '距离期末考还有3周，帮我结合薄弱学科制定一份符合我学段作息的复习计划'
examples_en:
  - 'I got this question wrong. Diagnose the 4D root cause and give me one grade-appropriate variant.'
  - 'I just learned a new concept. Test my understanding with the Feynman technique.'
  - 'Final exams are 3 weeks away. Build a realistic review schedule targeting my weak subjects.'
grade_bands:
  - 小学中段
  - 小学高段
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-hub
displayName: 小高与初高中·全科错题本与学习计划总台
summary: '面向小学高段及初高中生的全科错题四维归因、费曼学习法检验、康奈尔笔记整理、复习计划、专注番茄钟与初高衔接总台。'
---

# 小高与初高中·全科错题本与学习计划总台

> 承接“这道题/此事该找谁”跨学科分流咨询与全景月报、各科错题初次“帮我记下来”或按错题本四维定位（未派发交接前统一归总台）、学习DNA档案、康奈尔笔记提炼与检索、费曼检验、周复盘、整章考前复习计划与30天计划、提醒、番茄钟、8周兴趣探索、中考后准高一选科/开课咨询与初高衔接补地基及初中开卷方法；单科具体题目作答或好词佳句写作素材收藏进对应学科套件。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-skill-coordinator/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 小中至高中·学习DNA | `subskills/xiaozhi-learning-dna/SKILL.md` | 学生跨学科学习DNA长期档案中枢（小中至高三）。在明确授权下建立、查看、更正、导出与删除学科强弱、错因与情绪档案；单题答疑转各科教练，日常错题计数转 xiaozhi-correction-notebook。 |
| 小中至高中·智能错题本 | `subskills/xiaozhi-correction-notebook/SKILL.md` | 全科错题归档、四维错因定位与28天顽固弱项唯一计数中枢（小中至高三）。各科做错的题第一次“帮我记下来”都归这里，复盘根因并出同类题；正在做的题转各科解题教练，学科子类型细分转对应错误DNA或学科教练。 |
| 小中至高中·IM智能提醒 | `subskills/xiaozhi-im-reminder/SKILL.md` | 全库唯一提醒发送中枢（小中至高三）。将错题复测、到期词卡与计划任务合并为每日摘要并严守学段免打扰窗口；仅在明确要求设提醒时激活，错题重讲转 xiaozhi-correction-notebook，排计划转 xiaozhi-learning-plan。 |
| 小中至高中·费曼学习法 | `subskills/xiaozhi-feynman-learning/SKILL.md` | 费曼学习法理解验证教练（小中至高三）。通过让学生把概念讲给小智听并追问边界，检验是否真正掌握；单题卡壳解答转各科解题教练，错题归档转 xiaozhi-correction-notebook。 |
| 小中至高中·每周学习复盘 | `subskills/xiaozhi-weekly-review/SKILL.md` | 每周学习复盘与证据型周报生成教练（小中至高三）。汇总一周错题、理解与专注记录生成个人复盘（家庭版需单独双授权）；单道错题讲评转 xiaozhi-correction-notebook，全景月报与跨技能路由转 xiaozhi-skill-coordinator。 |
| 小高与初高中·康奈尔笔记 | `subskills/xiaozhi-cornell-notes/SKILL.md` | 康奈尔结构化课堂笔记与笔记检索教练（小高至高三）。将课堂内容提炼为线索栏、笔记栏与总结并支持按主题回查已存笔记；错题记录转 xiaozhi-correction-notebook。 |
| 小中至高中·学习系统协调器 | `subskills/xiaozhi-skill-coordinator/SKILL.md` | 学习系统协调器与全景月报中枢（小中至高三）。承接“这道题/此事该找谁或哪个功能”的分流咨询、跨技能联动去重与授权后五维月报汇总；直接解题转各科教练，周报转 xiaozhi-weekly-review。 |
| 小高与初高中·30天学习计划制定师 | `subskills/xiaozhi-learning-plan/SKILL.md` | 30天学习计划与执行跟进师（小高至高三，小高用周计划版）。基于真实学情拆解阶段目标并跟踪偏差（家庭看板需授权）；单次番茄钟专注转 xiaozhi-time-focus-coach。 |
| 小中至高中·时间与专注力教练 | `subskills/xiaozhi-time-focus-coach/SKILL.md` | 时间账本与番茄钟专注力教练（小中至高三）。记录学习时间流向、识别黄金时段并按学段参数运行番茄钟与分心复盘；跨周学习排期转 xiaozhi-learning-plan。 |
| 小高与初高中·跨学科侦探周 | `subskills/xiaozhi-cross-subject-detective/SKILL.md` | 跨学科主题探究侦探教练（小高至高三）。围绕真实议题串联多学科概念并写入跨科概念图谱；单一学科常规解题与史料分析请转对应学科技能。 |
| 小中至高中·兴趣成长探索计划 | `subskills/xiaozhi-interest-explorer/SKILL.md` | 长周期兴趣探索与8周试探教练（小中至高三）。通过每周微挑战帮学生区分浅层喜好与持久内在兴趣（建档需监护/本人授权）；学科提分计划转 xiaozhi-learning-plan。 |
| 初高中·初高衔接规划师 | `subskills/xiaozhi-bridge-planner/SKILL.md` | 初高衔接诊断与补地基规划师（中考后至高一上学期）。排查语数英物化史生地衔接断层、解决高一开学跟不上并排定先补地基再学新课计划；单点讲解转对应高中学科技能。 |
| 初中·开卷答题教练 | `subskills/xiaozhi-openbook-coach/SKILL.md` | 初中开卷考试方法教练（初中）。专教考前三级教材索引构建、考场快速定位与“材料+教材观点”答题组织方法；道德与法治具体观点不代写，史地生学科题转对应技能。 |
