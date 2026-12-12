---
name: xiaozhi-suite-chemistry
description: '⚗️ 小智化学导师套件：宏微符三重表征解题、化学六维错因DNA、八级化学用语过关、微观粒子想象与安全实验探究。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: ⚗️ 小智化学导师套件
version: 3.0.5
author: 小智伴学
category: student-suite
grade_bands:
  - 初中
  - 高中
tags:
  - 小智伴学
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-chemistry
displayName: ⚗️ 小智化学导师套件
summary: '宏微符三重表征解题、化学六维错因DNA、八级化学用语过关、微观粒子想象与安全实验探究。'
---

# ⚗️ 小智化学导师套件

> 宏微符三重表征解题、化学六维错因DNA、八级化学用语过关、微观粒子想象与安全实验探究。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-chemistry-problem-coach/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| ⚗️ 化学解题教练 | `subskills/xiaozhi-chemistry-problem-coach/SKILL.md` | 化学四步法解题教练（初中至高三必修与选必）。按定物质、宏微符三重表征、写式列式与守恒检验启发解题；化学错因深度归档转 xiaozhi-chemistry-error-dna。 |
| 🧬 化学错误DNA | `subskills/xiaozhi-chemistry-error-dna/SKILL.md` | 化学错因DNA六维归因系统（初中至高三）。接收错题本推送按HS/HM/HC/HR/HE/HQ定位子类型与纯净版验证；初次收录错题转 xiaozhi-correction-notebook，当下解题转 xiaozhi-chemistry-problem-coach。 |
| 🔤 化学用语与方程式教练 | `subskills/xiaozhi-chemistry-notation-coach/SKILL.md` | 化学用语与方程式八级过关教练（初中至高三）。覆盖化学式、配平及高中必修的离子方程式、电子式、电极反应与结构简式；微观原子守恒想象转 xiaozhi-chemistry-micro-visualizer，综合推断计算转 chemistry-problem-coach。 |
| 💎 微观世界想象器 | `subskills/xiaozhi-chemistry-micro-visualizer/SKILL.md` | 化学微观粒子想象器（初中至高三）。用现象→粒子→符号三步图景与失效边界讲清电离水解、化学键与动态平衡本质；定量解题转 xiaozhi-chemistry-problem-coach。 |
| 🧪 化学实验探究教练 | `subskills/xiaozhi-chemistry-lab-coach/SKILL.md` | 化学必做实验探究与安全教练（初中8个+高中18个必做实验）。严守化学实验安全红线，引导装置选择、现象结论区分与检验除杂设计；物理电学光学实验转 xiaozhi-physics-lab-coach，方程式专项转 chemistry-notation-coach。 |
