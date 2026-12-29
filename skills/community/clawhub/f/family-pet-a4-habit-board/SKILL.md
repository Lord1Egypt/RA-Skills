---
name: family-pet-a4-habit-board
display_name: "21天A4可打印习惯打卡板 · 积分宠物记"
display_name_en: "21-Day Printable A4 Fridge Habit Board · Family Pet"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "为 3–12 岁儿童家庭生成可贴在冰箱或书桌前的 21 天 A4 无屏纸质习惯打卡板与三周里程碑，覆盖全部 6 套官方零隐私习惯方案（minimal 极简黑白 / colorful 纯白底省墨彩绘版），支持旗舰 CLI / Streamable HTTP MCP 实时生成与纸面涂星确认式同步，并内置离线 Markdown 周历模板。"
description_zh: "平日纸面无屏涂星护眼 + 周末集中喂宠的 21 天 A4 习惯打卡板技能：覆盖 6 套官方方案包、1240×1754 纯白底省墨排版与纸质表积分同步复盘。"
description_en: "21-day screen-free printable A4 fridge habit board generator covering all 6 official zero-PII packs with minimal and colorful ink-saving layouts, 3-week milestones, non-material wish bars, G5-confirmed paper-to-app sync, and offline print fallback."
examples_zh:
  - "帮我生成一份贴在冰箱上的 21 天 A4 儿童习惯打卡表（萌宠彩绘省墨版），附上三周里程碑和亲子心愿栏"
  - "家里 5 岁幼儿园孩子要练早睡刷牙，帮我出一份 kinder_bedtime 主题的 21 天极简黑白省墨打卡板"
  - "二胎家庭各自贴一张独立冰箱打卡表，帮我按 two_kids_harmony 生成无攀比 21 天家庭公约网格"
  - "孩子今天在纸质 A4 打卡板上完成了阅读和跳绳涂星，先向我确认分值再帮我同步记录 rt_3 和 rt_21"
examples_en:
  - "Generate a 21-day printable A4 fridge habit board (colorful ink-saving preview) with 3-week milestones and wish bar"
  - "Create a minimal black-and-white printable 21-day A4 bedtime checklist using the kinder_bedtime pack"
  - "Build a non-competitive 21-day A4 sibling cooperation board based on two_kids_harmony"
  - "Confirm with me first, then sync today's paper stars for rt_3 (reading) and rt_21 (outdoor exercise) to our family account"
---

# 21天A4可打印习惯打卡板 · 积分宠物记

本专项技能践行 **「平日纸面无屏涂星护眼 + 晚间/周末集中同步喂宠」** 理念，全覆盖 6 套官方零隐私习惯方案包，支持**双模式无缝执行**。

## 一、 模式 A：在线实时生成与纸面涂星同步（CLI / Streamable HTTP MCP）

当已安装旗舰技能 `clip2md/family-pet-habits` 的 `scripts/family_pet_cli.py` 或客户端已连接 `https://pet.clip2md.cn/mcp`（授权端点 `https://pet.clip2md.cn/mcp/oauth`）时：

1. **免登录生成 21 天 A4 打卡板**：
   - 按家庭需求选择 6 套官方 `planPackId` 之一（`grade1_homework` / `kinder_bedtime` / `two_kids_harmony` / `vacation_self_discipline` / `focus_booster` / `sports_eyecare`）与打印主题 `theme`（`colorful` 纯白底省墨萌宠彩绘版 / `minimal` 极简黑白线框版）。
   - MCP 工具：`generate_printable_board_kit`（`{"planPackId": "grade1_homework", "theme": "colorful"}`），可按需串联 `preview_pet_companions` 选配开局萌宠。
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py printable-board --plan-pack-id grade1_homework --theme colorful --json`
2. **纸质涂星 G5 确认式同步与周末 7 日清表复盘**：
   - 当家长口述纸面打勾项请求同步时，将勾选行为映射为官方 `rt_*` ID，**必须先向家长确认**目标脱敏槽位（`宝贝#1`/`宝贝#2`）、任务 ID 与 `[-100, 100]` 非零分值，确认后调用 `record_habit_checkin` 或 `checkin --task-id rt_3 --amount 15 --reason-code paper_board_sync --yes --json`。
   - **周末 7 日周报复盘 SOP**：每周六早 `09:00` 或周日晚 `20:00` 运行 `get_weekly_parent_diagnosis` / `weekly-review --days 7 --json`，对照冰箱纸质表补录漏同步星星、核查 `streakShields` 断签保护盾；满 21 天后保留旧表作为成长纪念墙再换新包。

## 二、 模式 B：零登录离线 A4 周历降级 SOP

未启用在线工具或家长直接粘贴自拟任务时，立即读取 `references/methodology.md` 零中断输出：

1. **所选官方方案的 5 项习惯及参考分值**（严格对齐官方 `rt_*` 清单，零隐私表头使用 `宝贝#1`）；
2. **可直接打印的 21 天 A4 周历 Markdown 涂星网格**（周一至周日 `□` 格 + 第 1 周适应节律 / 第 2 周稳定连胜 / 第 3 周自主内化里程碑）；
3. **非物质家庭心愿兑换栏**（如公园骑行、绘本故事、全家桌游夜，绝无现金或赌博）；
4. **省墨打印与漏格安抚说明**（漏格留白画护盾不打红叉，附 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill` 获取 `1240×1754` 纯白底高清彩绘版指引）。

## 三、 合规与儿童隐私护栏

- **Zero-PII 红线**：打印表头与同步参数严禁包含孩子真实姓名、学校、班级或联系方式，统一采用 `宝贝#1` / `宝贝#2`。
- **G5 确认与幂等防重**：同步纸面星星前须经家长确认；超时先用只读 `today-brief` / `get_family_today_brief` 核查，避免重复入账。
- **护眼与非物质激励**：坚持 4:1 正负激励比、20-20-20 护眼休息与 21:00–07:00 晚安宵禁，绝不代喂宠物或代拆盲盒。
