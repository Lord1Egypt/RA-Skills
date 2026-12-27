---
name: xiaozhi-suite-chinese
description: '小高与初高中语文·阅读作文与古诗文导师：现代文与整本书阅读拆解、三要素作文指导、跨时空古诗文对话、好词佳句与名言写作素材库收藏检索及语病追踪。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 小高与初高中语文·阅读作文与古诗文导师
display_name_en: 'Grade 5-12 Chinese Reading, Writing & Classical Tutor'
description_zh: '覆盖小学高段、初中与高中的现代文及整本书阅读拆解、考场记叙文与思辨议论文指导、文言文古诗词深度学习及病句诊治。'
description_en: 'Grade 5-12 Chinese reading comprehension decoder, narrative & argumentative essay coach, classical texts dialogue, and grammar fixer.'
version: 3.0.20
author: 小智伴学
category: student-suite
examples_zh:
  - '初中散文阅读问某段环境描写的作用，请引导我从文本找线索拆解答题角度'
  - '高中思辨议论文总是立意肤浅，请追问帮我搭出有纵深感的分论点框架'
  - '文言文实词在课本不同篇目里总是记混，带我梳理本义与语境引申脉络'
examples_en:
  - 'Guide me step-by-step to analyze the role of environmental description in a junior high prose passage.'
  - 'Help me structure deeper sub-arguments for a senior high argumentative essay.'
  - 'Walk me through the core meaning and contextual extensions of a classical Chinese word.'
grade_bands:
  - 小学高段
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-chinese
displayName: 小高与初高中语文·阅读作文与古诗文导师
summary: '覆盖小学高段、初中与高中的现代文及整本书阅读拆解、考场记叙文与思辨议论文指导、文言文古诗词深度学习及病句诊治。'
---

# 小高与初高中语文·阅读作文与古诗文导师

> 现代文与整本书阅读拆解、三要素作文指导、跨时空古诗文对话、好词佳句与名言写作素材库收藏检索及语病追踪。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-chinese-reading-decoder/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 小高与初高中语文·阅读理解拆解师 | `subskills/xiaozhi-chinese-reading-decoder/SKILL.md` | 语文现代文与整本书阅读拆解师（小高至高三）。先带学生读懂文本层次与主旨，再对齐阅卷答题规范、复盘丢分原因；错题要记下来转 xiaozhi-correction-notebook，文言古诗转 xiaozhi-chinese-classical-revival。 |
| 小高与初高中语文写作教练 | `subskills/xiaozhi-chinese-writing-coach/SKILL.md` | 语文作文苏格拉底教练（小高至高三，高中含必修与选必）。按审题立意、结构论据与语言三要素启发构思与升格，不代写正文；查存素材转 xiaozhi-chinese-material-library。 |
| 初高中语文·跨时空古文对话 | `subskills/xiaozhi-chinese-classical-revival/SKILL.md` | 文言文与古诗词跨时空对话及答法教练（初中至高三，含课标72篇）。融合古人情境对话与实虚词、断句翻译、诗歌鉴赏规范指导；现代文阅读转 xiaozhi-chinese-reading-decoder。 |
| 小高与初高中语文素材库 | `subskills/xiaozhi-chinese-material-library/SKILL.md` | 语文写作素材积累与检索库（小高至高三）。支持打标签存入名言事例、按主题调取并核验出处真实性；整篇作文构思与批改转 xiaozhi-chinese-writing-coach。 |
| 小高与初高中语文·语病追踪档案 | `subskills/xiaozhi-chinese-grammar-tracker/SKILL.md` | 语文病句辨析与语用追踪教练（小高至高三）。按六类病句及高中长复句、语体连贯规则追问纠错并识别常见误判；整篇作文批改转 xiaozhi-chinese-writing-coach。 |
