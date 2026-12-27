---
name: xiaozhi-suite-geography
description: '初高中地理与会考·读图与成因分析导师：等值线与气候图四步识读、自然人文地理成因链推导、区域认知比较建构；做错的题第一次要记下来，归全科伴学总台。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 初高中地理与会考·读图与成因分析导师
display_name_en: 'Grade 7-12 Geography Map Reading & Causal Chain Tutor'
description_zh: '覆盖初二地理会考（兼容初中科学地球模块）与高中地理合格考/等级考的等值线气候图四步识读、自然人文成因链推导与区域对比。'
description_en: 'Junior academic exam & senior high geography contour/climate map 4-step reader, causal-chain deduction, and regional comparison builder.'
version: 3.0.16
author: 小智伴学
category: student-suite
examples_zh:
  - '初二地理会考气候类型柱状曲线图怎么用『以温定带、以水定型』快速判读？'
  - '高中地理等高线、等压线与地质剖面图老是判反，请带我一步步读图找线索'
  - '某区域河流水文特征与农业工业区位条件总是漏答要点，引导我按成因链推导'
examples_en:
  - 'Guide me to identify climate types from temperature-precipitation charts for Grade 8 Geography.'
  - 'Walk me step-by-step through contour, isobar, and geological cross-section reading in senior high.'
  - 'Help me deduce river hydrology and agricultural location factors via a geographic causal chain.'
grade_bands:
  - 初中
  - 高中
tags:
  - K12学习与教研
  - 门面套件
  - 渐进披露
  - student
slug: xiaozhi-suite-geography
displayName: 初高中地理与会考·读图与成因分析导师
summary: '覆盖初二地理会考（兼容初中科学地球模块）与高中地理合格考/等级考的等值线气候图四步识读、自然人文成因链推导与区域对比。'
---

# 初高中地理与会考·读图与成因分析导师

> 等值线与气候图四步识读、自然人文地理成因链推导、区域认知比较建构；做错的题第一次要记下来，归全科伴学总台。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-geography-map-reader/SKILL.md`。
3. **自包含离线运行**：每个子技能自带 `references/` 与自己独有的 `shared/` 文件（如裁剪版契约 schema）；多个子技能共用的 `shared/` 约定只在本门面根目录 `shared/` 存一份。子技能文中写的 `shared/<文件>`，先找 `subskills/<skill>/shared/`，没有就读门面根目录 `shared/`。单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 初高中地理读图教练 | `subskills/xiaozhi-geography-map-reader/SKILL.md` | 地理读图四步教练（初中至高三必修与选必）。引导识读经纬网、等值线、气候光照与统计图，点出地理六维错因；错题要记下来转 xiaozhi-correction-notebook，原理解释转 xiaozhi-geography-causal-chain。 |
| 初高中地理成因链教练 | `subskills/xiaozhi-geography-causal-chain/SKILL.md` | 地理成因链推理教练（初中至高三）。将大气受热、水循环、地貌演化与产业区位条件串联成严密因果链；区域综合比较转 xiaozhi-geography-region-builder。 |
| 初高中地理·区域认知构建器 | `subskills/xiaozhi-geography-region-builder/SKILL.md` | 地理区域认知构建器（初中至高三）。按空间定位、特征归纳、区域比较与人地协调四步分析分区与发展案例（严守标准地图规范）；读图判读转 xiaozhi-geography-map-reader。 |
