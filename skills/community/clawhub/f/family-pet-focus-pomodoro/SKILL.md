---
name: family-pet-focus-pomodoro
display_name: "小学生专注力番茄钟教练 · 积分宠物记"
display_name_en: "Kids Pomodoro Focus & Anti-Distraction Coach · Family Pet"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "针对 6–12 岁小学生写作业走神发呆、坐不住频繁喝水上厕所、书桌杂乱与粗心错题不订正等专注力痛点，基于「2 分钟净桌 + 15–25 分钟阶梯番茄专注 + 20-20-20 护眼休息」匹配积分宠物记官方 focus_booster 方案与 21 天专注 A4 打卡板，支持 CLI / Streamable HTTP MCP 与离线降级。"
description_zh: "面向 6–12 岁小学生的阶梯番茄钟专注训练技能：围绕 rt_100/rt_33/rt_6/rt_44/rt_2 与 20-20-20 护眼建立可控专注循环，支持确认式轻打卡与周末 7 日复盘。"
description_en: "Stepped Pomodoro focus coach for elementary students (ages 6–12) using focus_booster (rt_100, rt_33, rt_6, rt_44, rt_2) plus rt_35 20-20-20 eye-care breaks, anti-distraction desk reset, G5-confirmed check-ins, and offline fallback."
examples_zh:
  - "孩子写作业 5 分钟就走神要喝水上厕所，做题粗心不自查，帮我设计小学生阶梯番茄钟训练方案和 21 天打卡板"
  - "一年级孩子坐不住整整 25 分钟怎么办？帮我按 15 分钟缩微番茄钟和净桌仪式拆解 4:1 专注流程"
  - "宝贝#1今天完成了净桌和一轮 25 分钟番茄专注并独立自查作业，先向我确认分值再记录 rt_33、rt_6 和 rt_44"
  - "帮我做一份本周小学生专注力 7 日周报复盘，看看清桌面和番茄轮次达标率以及护盾余量"
examples_en:
  - "My elementary student loses focus every 5 minutes and skips self-checking; design a stepped Pomodoro focus plan and 21-day board"
  - "How should we scale from 15-minute mini-Pomodoros to 25-minute sprints for a 7-year-old without causing frustration?"
  - "Confirm with me first, then log rt_33 (+10 desk clear), rt_6 (+20 Pomodoro focus), and rt_44 (+15 independent review)"
  - "Generate our 7-day weekend Pomodoro focus diagnosis and check remaining streak shields"
---

# 小学生专注力番茄钟教练 · 积分宠物记

本专项技能面向 **6–12 岁小学阶段孩子** 写作业分心走神、书桌杂乱、频繁借口离座与粗心不自查等专注痛点，以官方 **`focus_booster`** 方案为核心，建立「**生理预热 → 2 分钟净桌 → 15–25 分钟阶梯番茄专注 → 20-20-20 护眼 + 火眼金睛自检**」闭环，支持**双模式执行**。

## 一、 模式 A：在线实时规划与专注轻打卡（CLI / Streamable HTTP MCP）

当已安装旗舰技能 `clip2md/family-pet-habits` 的 `scripts/family_pet_cli.py` 或客户端已连接 `https://pet.clip2md.cn/mcp`（授权端点 `https://pet.clip2md.cn/mcp/oauth`）时：

1. **免登录匹配专注力方案与 21 天 A4 专注打卡板**：
   - MCP 工具：`recommend_habit_plan`（`{"scenario": "focus_booster", "ageGroup": "age_6_9"}` 或 `"age_10_plus"`）+ `generate_printable_board_kit`（`{"planPackId": "focus_booster", "theme": "colorful"}`）+ 可选 `preview_pet_companions`（`{"category": "base"}`，重点推荐安静专注搭子**布偶雪球**）。
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py recommend-plan --pain-point "小学生写作业走神番茄钟专注" --age-group 6-8 --json` 与 `printable-board --plan-pack-id focus_booster --theme colorful --json`。
2. **已授权家庭 G5 确认式记分与周末 7 日专注复盘**：
   - 记分前须先向家长确认脱敏槽位（`宝贝#1`/`宝贝#2`）、官方任务 ID（`rt_100` 放学收心 +10、`rt_33` 书桌净空 +10、`rt_6` 番茄钟专注 25 分钟 +20、`rt_44` 独立检查作业 +15、`rt_2` 认真订正错题 +15，搭配 `rt_35` 20-20-20 远眺护眼 +10）与 `[-100, 100]` 非零整数分值，确认后调用 `record_habit_checkin` 或 `checkin --task-id rt_6 --amount 20 --reason-code pomodoro_focus_done --yes --json`。
   - **周末 7 日周报复盘 SOP**：每周六早 `09:00` 或周日晚 `20:00` 运行 `get_weekly_parent_diagnosis` / `weekly-review --days 7 --json`，对比净桌达标率与完整番茄轮次，结合 `streakShields` 护盾温和阶梯递增单轮时长（绝不第一天就苛责加码）。

## 二、 模式 B：零登录离线专注训练降级 SOP

未连接 MCP 或未安装 CLI 时，立即读取 `references/methodology.md` 零中断输出：

1. **分学段阶梯番茄时长方案**（6–7 岁 15 分钟缩微番茄起跑 → 8–9 岁 20–25 分钟巩固 → 10–12 岁 25 分钟 2–3 轮 + 每轮 5 分钟 20-20-20 远眺护眼）；
2. **`focus_booster` 官方 5 项专注习惯表 + 21 天 A4 周历打卡网格**；
3. **非物质专注心愿**（免做一次小家务券 50 分 / 自选科普实验盒 120 分）与「小老师红笔 3 步自检法」（漏题→计算→单位标点）；
4. **3 句走神/离座/粗心家长降噪脚本**及 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill` 同步指南。

## 三、 合规边界与儿童健康护栏

- **非医疗声明**：提供家庭日常行为脚手架与番茄钟时间管理工具，不替代医疗级 ADHD 或注意力缺陷临床诊断。
- **Zero-PII & G5 确认**：绝不传输孩子真名、学校、年级班级或试卷照片隐私，全程使用 `宝贝#1`/`宝贝#2`；记分前必须经家长确认；超时先查 `today-brief` 防重。
- **护眼宵禁与非物质激励**：每轮专注结束强制穿插 20-20-20 远眺休息，严守 21:00–07:00 晚安宵禁，绝不代喂宠物或设现金利诱。
