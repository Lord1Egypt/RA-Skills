---
name: family-pet-vacation-eyecare
display_name: "寒暑假控屏防沉迷与护眼作息表 · 积分宠物记"
display_name_en: "Vacation Screen-Time Balance & Eye-Care Planner · Family Pet"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "针对 6–12 岁儿童寒暑假沉迷手机平板、赖床作息紊乱与户外运动不足导致的用眼疲劳，基于 4:1 非对抗屏幕契约匹配积分宠物记官方 vacation_self_discipline 与 sports_eyecare 方案，涵盖 20-20-20 远眺、到点主动放屏与 21:00–07:00 晚安宵禁，支持 CLI / Streamable HTTP MCP 及离线完整降级。"
description_zh: "面向 6–12 岁家庭的寒暑假控屏与近视防控作息技能：用非对抗屏幕契约、户外运动与 20-20-20 护眼替代硬抢手机，支持 A4 打卡板、确认式记星与周末 7 日复盘。"
description_en: "Vacation screen-time balance and eye-care routine planner for ages 6–12 built on vacation_self_discipline and sports_eyecare, pairing 4:1 screen pacts, 20-20-20 eye breaks, outdoor exercise, G5-confirmed check-ins, and offline fallback."
examples_zh:
  - "放寒暑假孩子天天抱平板刷短视频还赖床，担心近视加深，帮我制定一份假期控屏与护眼自律作息方案"
  - "9 岁孩子暑假不肯出门运动，帮我按 sports_eyecare 生成 21 天跳绳护眼 A4 冰箱打卡表和屏幕契约"
  - "孩子今天到点主动放下平板并户外跳绳 30 分钟，先向我确认分值再记录 rt_36 和 rt_21 积分"
  - "假期准备带娃出游几天，帮我查一下近 7 天假期作息周报和断签保护盾余量"
examples_en:
  - "Build a winter/summer vacation screen-time pact and eye-care routine for an 8-year-old who stays up late on tablets"
  - "Generate a 21-day printable A4 outdoor exercise and 20-20-20 eye-care board from the sports_eyecare pack"
  - "Confirm with me first, then log +15 points each for rt_36 (putting down screen on time) and rt_21 (30-min outdoor exercise)"
  - "Run our 7-day vacation habit weekly diagnosis and check streak shields before a family trip"
---

# 寒暑假控屏防沉迷与护眼作息表 · 积分宠物记

本专项技能面向 **6–12 岁儿童假期与居家护眼场景**，以「**屏幕契约替代硬抢手机 + 自然光户外运动替代刷屏**」为核心，联动官方 **`vacation_self_discipline`** 与 **`sports_eyecare`** 两套方案包，支持**双模式执行**。

## 一、 模式 A：在线实时规划与家庭轻打卡（CLI / Streamable HTTP MCP）

当工作区已安装旗舰技能 `clip2md/family-pet-habits` 的 `scripts/family_pet_cli.py` 或客户端已连接 `https://pet.clip2md.cn/mcp`（授权端点 `https://pet.clip2md.cn/mcp/oauth`）时：

1. **免登录匹配假期/护眼主方案**：
   - 偏假期作息/赖床/阅读平衡 → `vacation_self_discipline`（`rt_27`/`rt_3`/`rt_35`/`rt_9`/`rt_8`）；
   - 偏近视防控/户外跳绳/坐姿/到点放屏 → `sports_eyecare`（`rt_21`/`rt_35`/`rt_57`/`rt_36`/`rt_26`）。
   - MCP 工具：`recommend_habit_plan` + `generate_printable_board_kit`（`theme: "colorful"`）。
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py recommend-plan --pain-point "寒暑假控屏护眼" --age-group 6-8 --json` 与 `printable-board --plan-pack-id sports_eyecare --theme colorful --json`。
2. **已授权家庭 G5 确认式记星与周末 7 日周报复盘**：
   - 记分前须先向家长确认脱敏槽位（`宝贝#1`/`宝贝#2`）、官方任务 ID（如 `rt_36` 到点放屏 +15、`rt_21` 跳绳/户外 30 分钟 +15、`rt_35` 20-20-20 远眺 +10、`rt_57` 眼保健操 +10、`rt_26` 端正坐姿 +10、`rt_27` 按时起床 +10、`rt_8` 21:00 早睡 +15）与 `[-100, 100]` 整数分值，确认后调用 `record_habit_checkin` 或 `checkin --task-id rt_36 --amount 15 --reason-code screen_time_kept --yes --json`。
   - **周末 7 日周报复盘 SOP**：每周六早 `09:00` 或周日晚 `20:00` 调用 `get_weekly_parent_diagnosis` / `weekly-review --days 7 --json`，检查户外护眼达成率与 `streakShields` 库存，长途旅行或春节走亲访友前提前补盾防断签焦虑。

## 二、 模式 B：零登录离线假期作息降级 SOP

未连接 MCP 或未安装 CLI 时，立即读取 `references/methodology.md` 零中断输出：

1. **三段式寒暑假作息框架**（上午晨起阅读 → 下午户外光照运动换取约定屏幕时段 → 20:30 后全面进入无屏亲子时间）；
2. **`vacation_self_discipline` / `sports_eyecare` 5 项官方习惯表 + 21 天 A4 周历打卡网格**；
3. **非物质户外亲子心愿**（周末亲子露营野餐 120 分 / 周末户外放风筝 60 分 / 自选益智手工或运动小装备 150 分）；
4. **3 句抢屏冲突家长降噪脚本**及 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill` 同步指南。

## 三、 合规边界与儿童护眼铁律

- **非医疗声明**：提供家庭日常行为习惯与 20-20-20 科学护眼节律，不替代专业眼科诊疗或配镜处方。
- **Zero-PII & G5 确认**：绝不传入儿童真名、学校、班级或出行地址，统一使用 `宝贝#1`/`宝贝#2`；记分前必须经家长确认；超时先查 `today-brief` 防重复写入。
- **防沉迷自洁设计**：白天纸面无屏涂星、每日仅需 1–2 分钟回家庭端由孩子亲手喂宠拆盲盒，21:00–07:00 自动进入晚安休眠宵禁，绝不代喂或设现金利诱。
