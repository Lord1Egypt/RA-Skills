---
name: xiaozhi-suite-geography
description: '🌍 小智地理导师套件：等值线与气候图四步识读、自然人文地理成因链推导、区域认知比较建构。'
compatibility: WorkBuddy / SkillHub / OpenClaw / ClawHub
license: MIT
display_name: 🌍 小智地理导师套件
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
slug: xiaozhi-suite-geography
displayName: 🌍 小智地理导师套件
summary: '等值线与气候图四步识读、自然人文地理成因链推导、区域认知比较建构。'
---

# 🌍 小智地理导师套件

> 等值线与气候图四步识读、自然人文地理成因链推导、区域认知比较建构。

## 一、渐进式按需路由协议（Progressive Disclosure）

1. **首轮轻装上阵**：仅根据下表识别用户当前意图，按需读取对应的单个 `subskills/<skill>/SKILL.md`，严禁一次性把全部子技能载入上下文。
2. **默认总控入口**：意图跨子域或尚不明确时，优先加载 `subskills/xiaozhi-geography-map-reader/SKILL.md`。
3. **自包含离线运行**：每个子技能已自带 `references/` 与裁剪版 `shared/` 契约副本，单装本门面包即可完整工作。

## 二、内嵌原子子技能路由矩阵

| 子技能名称 | 按需挂载相对路径 | 触发场景与边界摘要 |
| --- | --- | --- |
| 🗺️ 地理读图教练 | `subskills/xiaozhi-geography-map-reader/SKILL.md` | 地理读图四步教练与错因归档器（初中至高三必修与选必）。引导识读经纬网、等值线、气候光照与统计图并兼管地理六维错因；原理解释转 xiaozhi-geography-causal-chain。 |
| 🌀 地理成因链教练 | `subskills/xiaozhi-geography-causal-chain/SKILL.md` | 地理成因链推理教练（初中至高三）。将大气受热、水循环、地貌演化与产业区位条件串联成严密因果链；区域综合比较转 xiaozhi-geography-region-builder。 |
| 🌏 区域认知构建器 | `subskills/xiaozhi-geography-region-builder/SKILL.md` | 地理区域认知构建器（初中至高三）。按空间定位、特征归纳、区域比较与人地协调四步分析分区与发展案例（严守标准地图规范）；读图判读转 xiaozhi-geography-map-reader。 |
