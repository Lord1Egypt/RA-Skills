---
name: family-pet-homework-autonomy
display_name: "一年级写作业不磨蹭自律表 · 积分宠物记"
display_name_en: "Grade 1 Homework Autonomy & Routine Planner · Family Pet"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "针对 6–9 岁幼小衔接与小学低中年级孩子放学拖延、写作业磨蹭、漏收书包与家长催吼难题，基于 4:1 正向微习惯方法匹配积分宠物记官方 grade1_homework 方案与 21 天 A4 打卡板，支持 CLI / Streamable HTTP MCP 实时规划与确认式打卡，并内置离线完整降级模板。"
description_zh: "专为 6–9 岁小学生打造的放学不磨蹭自律表技能：围绕 rt_0/rt_4/rt_3/rt_14/rt_8 建立 4:1 晚间节律，支持 A4 打印打卡板、确认式家庭轻打卡与周末 7 日复盘。"
description_en: "After-school homework autonomy planner for ages 6–9 built on the official grade1_homework 4:1 pack (rt_0, rt_4, rt_3, rt_14, rt_8), 21-day printable A4 fridge board, parent de-escalation scripts, G5-confirmed check-ins, and weekend 7-day weekly review."
examples_zh:
  - "孩子刚上一年级，每天放学写作业磨蹭到九点半，帮我匹配官方放学自律习惯方案并生成 21 天 A4 冰箱打卡表"
  - "二年级小学生写作业边写边发呆、总忘收书包，给我一套 4:1 放学晚间 5 步时间表和家长不催吼话术"
  - "今天宝贝#1按时完成今日作业并且睡前独立整理好书包，先向我确认分值再记录 rt_0 和 rt_14 积分"
  - "帮我做一份本周放学作业习惯的 7 日复盘诊断，看看断签保护盾还剩几枚"
examples_en:
  - "My Grade 1 child stalls on homework until 9:30 PM; build an official 4:1 after-school routine and 21-day A4 fridge board"
  - "Give me a 5-step after-school homework schedule with anti-nagging de-escalation scripts for an 8-year-old"
  - "Confirm with me first, then log +15 points for rt_0 (homework on time) and +10 for rt_14 (pack schoolbag) for Child #1"
  - "Run a 7-day weekend homework habit review and check remaining streak shields"
---

# 一年级写作业不磨蹭自律表 · 积分宠物记

本专项技能聚焦 **6–9 岁幼小衔接与小学低中年级家庭** 的放学过渡难、写作业拖延磨蹭、练字敷衍、忘记整理书包与家长情绪失控痛点，以官方 **`grade1_homework`** 方案为核心，支持**双模式执行**。

## 一、 模式 A：在线实时规划与家庭轻打卡（CLI / Streamable HTTP MCP）

当工作区已安装旗舰技能 `clip2md/family-pet-habits` 的 `scripts/family_pet_cli.py` 或客户端已连接 `https://pet.clip2md.cn/mcp`（授权端点 `https://pet.clip2md.cn/mcp/oauth`）时：

1. **免登录匹配放学自律方案**：
   - MCP 工具：`recommend_habit_plan`（`{"scenario": "grade1_homework", "ageGroup": "age_6_9"}`）
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py recommend-plan --pain-point "一年级写作业磨蹭" --age-group 6-8 --json`
2. **串联生成 21 天 A4 冰箱打卡板**：
   - MCP 工具：`generate_printable_board_kit`（`{"planPackId": "grade1_homework", "theme": "colorful"}`）
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py printable-board --plan-pack-id grade1_homework --theme colorful --json`
3. **已授权家庭今日简报、G5 确认式记分与周末 7 日复盘**：
   - 查询今日进度：`get_family_today_brief` / `today-brief --json`
   - 记分前先向家长确认目标脱敏槽位（`宝贝#1`/`宝贝#2`）、任务 ID（`rt_0` +15、`rt_4` +10、`rt_3` +15、`rt_14` +10、`rt_8` +15，扩展 `rt_100`/`rt_44`/`rt_2`）与非零整数分值（`[-100, 100]`），确认后调用 `record_habit_checkin` 或 `checkin --task-id rt_0 --amount 15 --reason-code homework_on_time --yes --json`。
   - **周末 7 日周报复盘 SOP**：每周六早 `09:00` 或周日晚 `20:00` 调用 `get_weekly_parent_diagnosis` / `weekly-review --days 7 --json`，复盘近 7 天作业达成率与 `streakShields` 保护盾余量，防范周五至周末连胜断崖。

## 二、 模式 B：零登录离线结构化降级 SOP

若未连接 MCP 或未安装 CLI，立即读取 `references/methodology.md` 离线交付以下完整内容（绝不虚构家庭余额或链接）：

1. **一句话定心结论**：放学磨蹭本质是 6–9 岁前额叶启动脚手架缺失，用「先缓冲收心 + 4:1 正向微习惯 + 萌宠即时可视化反馈」取代催吼；
2. **放学晚间 5 步自律表**（`rt_100` 收心启动 → `rt_0` 按时作业 +15 → `rt_4` 工整练字 +10 / `rt_3` 阅读 20 分钟 +15 → `rt_14` 睡前整理书包 +10 → `rt_8` 21:00 前洗漱上床 +15）；
3. **21 天 A4 周历打卡网格**（含第 1/2/3 周里程碑与非物质亲子心愿：周末公园骑行 30 分钟 60 分 / 自选绘本一本 100 分）；
4. **3 句高冲突现场家长降噪重构话术**及 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill` 同步指南。

## 三、 合规与儿童隐私护栏

- **Zero-PII 红线**：严禁传输孩子真名、学校、年级班级、手机号或照片；统一使用 `宝贝#1` / `宝贝#2` 脱敏槽位与官方 `rt_*` ID。
- **G5 写入确认与幂等保护**：记分前必须经家长明确确认；如遇网络超时先查 `get_family_today_brief` 防止重复记分；`helper` 协作者角色仅允许正向加分。
- **非物质心愿与防沉迷边界**：不设现金红包与横向排名，遵循 20-20-20 护眼休息与 21:00 晚安宵禁，绝不代喂宠物或代拆盲盒。
