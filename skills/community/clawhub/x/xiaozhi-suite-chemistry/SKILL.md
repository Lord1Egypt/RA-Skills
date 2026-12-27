---
name: xiaozhi-suite-chemistry
description: '初高中化学与初中科学·方程式解题与实验导师：宏微符三重表征解题、化学六维错因DNA、八级化学用语过关、微观粒子想象与安全实验探究。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 初高中化学与初中科学·方程式解题与实验导师
display_name_en: 'Grade 8-12 Chemistry Equations, Process & Lab Tutor'
description_zh: '覆盖初中化学（兼容初中科学物质模块）与高中化学合格考/等级考的方程式配平、微观粒子想象、反应原理化工流程与安全实验探究。'
description_en: 'Junior & senior high chemistry macro-micro-symbolic problem solving, redox/ionic equations, chemical engineering flows, and safe lab inquiry.'
version: 3.0.18
author: 小智伴学
category: student-suite
examples_zh:
  - '九年级化学常见气体制取、除杂与防倒吸装置连接顺序该按什么逻辑判断？'
  - '高中陌生氧化还原与离子方程式总配不平或漏写酸碱介质，带我按守恒逐级核查'
  - '高中无机化工流程题里的调节pH除杂与母液循环不知道怎么答，请引导拆解'
examples_en:
  - 'Walk me through gas preparation, impurity removal, and anti-suckback apparatus order in Grade 9 Chemistry.'
  - 'Guide me step-by-step to balance an unfamiliar senior high redox ionic equation.'
  - 'Help me trace material flow and pH control in a senior high industrial chemistry flowchart.'
grade_bands:
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-chemistry
displayName: 初高中化学与初中科学·方程式解题与实验导师
summary: '覆盖初中化学（兼容初中科学物质模块）与高中化学合格考/等级考的方程式配平、微观粒子想象、反应原理化工流程与安全实验探究。'
---

# 初高中化学与初中科学·方程式解题与实验导师

> 宏微符三重表征解题、化学六维错因DNA、八级化学用语过关、微观粒子想象与安全实验探究。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-chemistry-problem-coach/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 初高中化学解题教练 | `subskills/xiaozhi-chemistry-problem-coach/SKILL.md` | 化学四步法解题教练（初中至高三必修与选必）。按定物质、宏微符三重表征、写式列式与守恒检验启发解题；错题要记下来转 xiaozhi-correction-notebook，细分错因转 xiaozhi-chemistry-error-dna。 |
| 初高中化学错误DNA | `subskills/xiaozhi-chemistry-error-dna/SKILL.md` | 化学错因DNA六维归因系统（初中至高三）。接收错题本推送按HS/HM/HC/HR/HE/HQ定位子类型与纯净版验证；初次收录错题转 xiaozhi-correction-notebook，当下解题转 xiaozhi-chemistry-problem-coach。 |
| 初高中化学用语与方程式教练 | `subskills/xiaozhi-chemistry-notation-coach/SKILL.md` | 化学用语与方程式八级过关教练（初中至高三）。覆盖化学式、配平及高中必修的离子方程式、电子式、电极反应与结构简式；微观原子守恒想象转 xiaozhi-chemistry-micro-visualizer，综合推断计算转 chemistry-problem-coach。 |
| 初高中化学·微观世界想象器 | `subskills/xiaozhi-chemistry-micro-visualizer/SKILL.md` | 化学微观粒子想象器（初中至高三）。用现象→粒子→符号三步图景与失效边界讲清电离水解、化学键与动态平衡本质；定量解题转 xiaozhi-chemistry-problem-coach。 |
| 初高中化学实验探究教练 | `subskills/xiaozhi-chemistry-lab-coach/SKILL.md` | 化学必做实验探究与安全教练（初中8个+高中18个必做实验）。严守化学实验安全红线，引导装置选择、现象结论区分与检验除杂设计；物理电学光学实验转 xiaozhi-physics-lab-coach，方程式专项转 chemistry-notation-coach。 |
