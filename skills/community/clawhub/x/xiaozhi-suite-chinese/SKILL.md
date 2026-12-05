---
name: xiaozhi-suite-chinese
description: '📖 小智语文导师套件：现代文与整本书阅读拆解、三要素作文指导、跨时空古诗文对话、好词佳句与名言写作素材库收藏检索及语病追踪。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 📖 小智语文导师套件
version: 3.0.0
author: 小智伴学
category: student-suite
grade_bands:
  - 小学高段
  - 初中
  - 高中
tags:
  - 小智伴学
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-chinese
displayName: 📖 小智语文导师套件
summary: '现代文与整本书阅读拆解、三要素作文指导、跨时空古诗文对话、好词佳句与名言写作素材库收藏检索及语病追踪。'
---

# 📖 小智语文导师套件

> 现代文与整本书阅读拆解、三要素作文指导、跨时空古诗文对话、好词佳句与名言写作素材库收藏检索及语病追踪。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-chinese-reading-decoder/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 📖 阅读理解拆解师 | `subskills/xiaozhi-chinese-reading-decoder/SKILL.md` | 语文现代文与整本书阅读拆解师（小高至高三）。先带学生读懂文本层次与主旨，再对齐阅卷答题规范，兼管语文错因维度；文言古诗转 xiaozhi-chinese-classical-revival。 |
| 🖊️ 语文写作教练 | `subskills/xiaozhi-chinese-writing-coach/SKILL.md` | 语文作文苏格拉底教练（小高至高三，高中含必修与选必）。按审题立意、结构论据与语言三要素启发构思与升格，不代写正文；查存素材转 xiaozhi-chinese-material-library。 |
| 跨时空古文对话 | `subskills/xiaozhi-chinese-classical-revival/SKILL.md` | 文言文与古诗词跨时空对话及答法教练（初中至高三，含课标72篇）。融合古人情境对话与实虚词、断句翻译、诗歌鉴赏规范指导；现代文阅读转 xiaozhi-chinese-reading-decoder。 |
| 📚 语文素材库 | `subskills/xiaozhi-chinese-material-library/SKILL.md` | 语文写作素材积累与检索库（小高至高三）。支持打标签存入名言事例、按主题调取并核验出处真实性；整篇作文构思与批改转 xiaozhi-chinese-writing-coach。 |
| 🔍 语病追踪档案 | `subskills/xiaozhi-chinese-grammar-tracker/SKILL.md` | 语文病句辨析与语用追踪教练（小高至高三）。按六类病句及高中长复句、语体连贯规则追问纠错并识别常见误判；整篇作文批改转 xiaozhi-chinese-writing-coach。 |
