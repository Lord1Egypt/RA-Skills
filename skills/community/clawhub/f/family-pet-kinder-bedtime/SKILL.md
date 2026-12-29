---
name: family-pet-kinder-bedtime
display_name: "幼小衔接早睡与自理养成 · 积分宠物记"
display_name_en: "Kindergarten Bedtime & Morning Self-Care Routine · Family Pet"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "面向 3–6 岁幼儿园与幼小衔接家庭，解决晚上哄睡难、抗拒刷牙洗漱、玩完玩具不归位、挑食与晨起穿衣磨蹭痛点，匹配积分宠物记官方 kinder_bedtime 4:1 早睡自理方案与 21 天 A4 打卡板，联动橘猫团子 21:00 同步晚安仪式，支持 CLI / Streamable HTTP MCP 与离线降级。"
description_zh: "专为 3–6 岁幼儿园与幼小衔接打造的早睡自理技能：以睡前 4 步可预期仪式和 21:00 宠物伴睡共情替代反复催促，覆盖 rt_8/rt_10/rt_15/rt_29/rt_17/rt_16。"
description_en: "Preschool & kindergarten bedtime and self-care routine coach for ages 3–6 using the official kinder_bedtime pack (rt_8, rt_10, rt_15, rt_29, rt_17, rt_16), 4-step wind-down ritual, 21:00 pet curfew, G5-confirmed check-ins, and offline fallback."
examples_zh:
  - "家里 5 岁幼儿园大班孩子每天晚上不肯刷牙睡觉、玩具满地不收，帮我定制 21:00 早睡与自理养成方案"
  - "帮我出一份 3–6 岁幼小衔接早睡自理的 21 天萌宠彩绘 A4 打卡板，适合不认字的小朋友看图涂星"
  - "今晚宝贝#1自己刷牙收好玩具 21:00 前躺床了，先向我确认分值再帮我静默记录 rt_10、rt_15 和 rt_8"
  - "帮我复盘近 7 天早睡自理周报，看看换季感冒期间需不需要补领断签保护盾"
examples_en:
  - "Create a gentle 21:00 bedtime and brushing/tidying routine for my 5-year-old who resists going to sleep"
  - "Generate a visual 21-day printable A4 bedtime checklist from kinder_bedtime suitable for a pre-reader"
  - "Confirm with me first, then silently log rt_10 (+10 brushing), rt_15 (+10 tidying toys), and rt_8 (+15 bedtime)"
  - "Review our 7-day bedtime consistency and check remaining streak shields after a sick week"
---

# 幼小衔接早睡与自理养成 · 积分宠物记

本专项技能面向 **3–6 岁幼儿园小中大班与幼小衔接家庭**，围绕官方 **`kinder_bedtime`** 方案，用「**固定睡前 4 步可预期仪式 + 橘猫团子 21:00 同步盖被子休眠**」温和化解哄睡、刷牙、收玩具与挑食难题，支持**双模式执行**。

## 一、 模式 A：在线实时规划与家庭轻打卡（CLI / Streamable HTTP MCP）

当已安装旗舰技能 `clip2md/family-pet-habits` 的 `scripts/family_pet_cli.py` 或客户端已连接 `https://pet.clip2md.cn/mcp`（授权端点 `https://pet.clip2md.cn/mcp/oauth`）时：

1. **免登录匹配早睡方案与萌宠搭档**：
   - MCP 工具：`recommend_habit_plan`（`{"scenario": "kinder_bedtime", "ageGroup": "under_6"}`）+ `generate_printable_board_kit`（`{"planPackId": "kinder_bedtime", "theme": "colorful"}`）+ 可选 `preview_pet_companions`（`{"category": "base"}`，重点推荐治愈系开局宠**橘猫团子**）。
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py recommend-plan --pain-point "幼儿园早睡刷牙自理" --age-group 3-5 --json` 与 `printable-board --plan-pack-id kinder_bedtime --theme colorful --json`。
2. **已授权家庭 G5 确认式静默记星与周末 7 日复盘**：
   - 坚持 **「睡前零屏、次日晨间喂宠」**：家长在孩子入睡后经口头确认，按官方 ID（`rt_8` 21:00 早睡 +15、`rt_10` 刷牙满 2 分钟 +10、`rt_15` 玩具归位 +10、`rt_29` 睡前绘本 +10、`rt_17` 光盘不挑食 +10、扩展 `rt_16` 自己穿叠衣服 +10）调用 `record_habit_checkin` 或 `checkin --task-id rt_8 --amount 15 --reason-code bedtime_on_time --yes --json`。
   - **周末 7 日周报复盘 SOP**：每周六早 `09:00` 或周日晚 `20:00` 调用 `get_weekly_parent_diagnosis` / `weekly-review --days 7 --json`，复盘早睡节律并检查 `streakShields` 护盾，换季生病或春节出行时绝不因断签责备孩子。

## 二、 模式 B：零登录离线早睡自理降级 SOP

未连接 MCP 或未安装 CLI 时，立即读取 `references/methodology.md` 离线交付：

1. **睡前 60 分钟 4:1 四步温柔仪式表**（20:00 收玩具 `rt_15` → 20:15 穿睡衣刷牙 `rt_16`/`rt_10` → 20:35 暖光绘本 `rt_29` → 20:55 陪小宠物关灯盖被 `rt_8`）；
2. **`kinder_bedtime` 官方 5 项习惯表 + 21 天无屏贴墙 A4 周历网格**；
3. **低门槛非物质心愿**（睡前多讲 1 个故事 30 分 / 周末去动物园 120 分）与长辈 `helper` 仅正分协同说明；
4. **3 句睡前哭闹/抗拒刷牙降噪脚本**及 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill` 同步指南。

## 三、 合规边界与儿童护眼早睡铁律

- **非医疗声明**：提供儿童行为节律与温和引导工具，不替代儿科睡眠障碍或营养医疗诊疗。
- **Zero-PII & G5 确认**：严禁传入幼儿姓名、小名、幼儿园名或照片，统一用 `宝贝#1`/`宝贝#2`；记分前必须经家长确认；超时先查 `today-brief` 防重复提交。
- **睡前零屏保护**：严禁睡前拿手机刺激幼儿，21:00–07:00 宠物自动进入晚安休眠，日常配合 20-20-20 护眼休息；绝不代喂宠物或设现金奖励。
