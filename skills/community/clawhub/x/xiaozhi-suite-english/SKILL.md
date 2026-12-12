---
name: xiaozhi-suite-english
description: '🔤 小智英语导师套件：阅读理解/七选五/完形语篇拆解（含 HKDSE 适配）、FSRS-6 智能词汇DNA、语法突破、听说与写作进化。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 🔤 小智英语导师套件
version: 3.0.5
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
slug: xiaozhi-suite-english
displayName: 🔤 小智英语导师套件
summary: '阅读理解/七选五/完形语篇拆解（含 HKDSE 适配）、FSRS-6 智能词汇DNA、语法突破、听说与写作进化。'
---

# 🔤 小智英语导师套件

> 阅读理解/七选五/完形语篇拆解（含 HKDSE 适配）、FSRS-6 智能词汇DNA、语法突破、听说与写作进化。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-english-reading-decoder/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 🔎 英语阅读与语篇拆解师 | `subskills/xiaozhi-english-reading-decoder/SKILL.md` | 英语阅读与完形七选五语篇拆解师（小高至高三，兼容HKDSE Paper 1）。用证据句同义定位、衔接三把锁与干扰项排雷追问理清语篇逻辑；单句语法转 xiaozhi-english-grammar-coach。 |
| 📖 智能词汇DNA系统 | `subskills/xiaozhi-english-vocabulary-dna/SKILL.md` | 智能英语词汇DNA与间隔复习系统（小高至高三）。按义教及高中必修、选必词表分级建卡，每日合并输出1张到期词卡与语境造句检验；语法纠错转 xiaozhi-english-grammar-coach。 |
| 📝 英语语法突破教练 | `subskills/xiaozhi-english-grammar-coach/SKILL.md` | 英语语法苏格拉底突破教练（小高至高三必修与选必）。用成分判断与追问帮学生自查时态、从句、非谓语与语法填空错误；阅读七选五转 xiaozhi-english-reading-decoder。 |
| 🎧 个性化英语听力训练师 | `subskills/xiaozhi-english-listening-trainer/SKILL.md` | 个性化英语听力微技能训练师（小高至高三）。按学段语速与生词密度控制生成可理解听力语料，定位M1-M8与态度听辨卡点；口语对话练习转 xiaozhi-english-speaking-coach。 |
| 🎙️ 英语口语陪练 | `subskills/xiaozhi-english-speaking-coach/SKILL.md` | 英语口语陪练、单词标准发音与表达复盘教练（小高至高三）。支持重音连读指导、情境对话与文化表达（转写态禁判音素）；整篇写作转 xiaozhi-english-writing-coach。 |
| ✍️ 英语写作进化教练 | `subskills/xiaozhi-english-writing-coach/SKILL.md` | 英语写作进化与读后续写教练（小高至高三）。从语法、词汇、语篇逻辑三维启发修改应用文与读后续写，不代写正文；单句语法点训练转 xiaozhi-english-grammar-coach。 |
