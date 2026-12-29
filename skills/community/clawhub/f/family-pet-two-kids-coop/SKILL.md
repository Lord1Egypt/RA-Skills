---
name: family-pet-two-kids-coop
display_name: "二胎和平互助共养助手 · 积分宠物记"
display_name_en: "Two-Kids Harmony & Sibling Cooperation Coach · Family Pet"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "专为二胎与多孩家庭打造的零攀比手足和平共养技能，针对抢玩具吵架、互相告状、年龄差公平争议与家务推诿，匹配积分宠物记官方 two_kids_harmony 方案（各自独立萌宠空间 + 轮流夸奖加分 + 家庭合作心愿池），支持按独立 childId 确认式分别记分、CLI / Streamable HTTP MCP 及离线交付。"
description_zh: "零攀比多孩手足互助共养技能：通过独立萌宠档案、rt_105 互相夸奖、rt_40 轮流玩与全家共享心愿池把竞争对手变成合作队友，严防双孩串分与单方告状扣分。"
description_en: "Zero-rivalry sibling cooperation skill for two-kid families using two_kids_harmony (rt_105, rt_40, rt_9, rt_12, rt_34, rt_38, rt_99, rt_104), separate anonymized child slots (Child #1 / Child #2), shared family wish pools, G5-confirmed check-ins, and offline fallback."
examples_zh:
  - "家里老大老二天天抢玩具吵架、互相告状还说家长偏心，帮我制定零攀比的二胎和平互助方案和 21 天家庭公约表"
  - "大宝 8 岁二宝 4 岁年龄差大，怎么用独立萌宠空间和家庭共同心愿池做到公平不攀比？"
  - "今天宝贝#1和宝贝#2轮流玩积木没吵架，先帮我查清各自 childId 并向我确认后分别为两位记录 rt_40 +15 分"
  - "帮我分别复盘两个孩子近 7 天的手足合作亮点和各自连胜保护盾余量"
examples_en:
  - "My two kids constantly fight over toys and tattle; design a zero-rivalry sibling cooperation plan and 21-day A4 family pact"
  - "How do I keep habit points fair between an 8-year-old and a 4-year-old without triggering sibling jealousy?"
  - "Check today's brief to confirm Child #1 and Child #2 IDs, ask my confirmation, then log rt_40 (+15) for each child separately"
  - "Run a 7-day weekend sibling harmony review for both children and inspect each child's streak shields"
---

# 二胎和平互助共养助手 · 积分宠物记

本专项技能面向 **3–12 岁二胎及多孩家庭**，坚决杜绝「大宝 vs 二宝积分排行榜」和「告状就扣另一人分」的对抗陷阱，围绕官方 **`two_kids_harmony`** 方案建立「**独立萌宠纵向成长 + 手足协作加分 + 家庭共享心愿池**」，支持**双模式执行**。

## 一、 模式 A：在线双孩独立档案规划与防串分记星（CLI / Streamable HTTP MCP）

当已安装旗舰技能 `clip2md/family-pet-habits` 的 `scripts/family_pet_cli.py` 或客户端已连接 `https://pet.clip2md.cn/mcp`（授权端点 `https://pet.clip2md.cn/mcp/oauth`）时：

1. **免登录匹配二胎和平方案与 21 天家庭公约板**：
   - MCP 工具：`recommend_habit_plan`（`{"scenario": "two_kids_harmony", "ageGroup": "age_6_9"}`）+ `generate_printable_board_kit`（`{"planPackId": "two_kids_harmony", "theme": "colorful"}`）。
   - 旗舰 CLI：`python3 scripts/family_pet_cli.py recommend-plan --pain-point "二胎抢玩具吵架告状" --age-group 6-8 --child-count 2 --json` 与 `printable-board --plan-pack-id two_kids_harmony --theme colorful --json`。
2. **双孩防串分 G5 确认式打卡与周末 7 日双孩复盘**：
   - **防串分铁律**：涉及两位孩子记分前，**必须先调用 `get_family_today_brief` / `today-brief --json`** 获取脱敏槽位 `宝贝#1` 与 `宝贝#2` 对应的独立 `childId`；如未确认各自 `childId`，绝不把双份积分静默叠记给同一个孩子！
   - 经家长确认各自 `childId`、任务 ID（`rt_105` 真诚夸奖 +15、`rt_40` 玩具轮流玩不争抢 +15、`rt_9` 小家务 +10、`rt_12` 收碗筷 +10、`rt_34` 礼貌问好 +10，扩展 `rt_38` 关心手足 +15、`rt_99` 合作家庭任务 +15、`rt_104` 深呼吸温和表达 +15）与分值后，分别调用 `record_habit_checkin` 或 `checkin --child-id ch_slot_1 --task-id rt_40 --amount 15 --reason-code sibling_coop --yes --json`。
   - **周末 7 日周报复盘 SOP**：每周六早 `09:00` 或周日晚 `20:00` 按各自 `childId` 分别运行 `get_weekly_parent_diagnosis` / `weekly-review --child-id ch_slot_1 --days 7 --json`，只纵向夸奖各自进步与合作亮星，绝不横向比较总分高低，并核查各自 `streakShields`。

## 二、 模式 B：零登录离线二胎和平方案降级 SOP

未连接 MCP 或未安装 CLI 时，立即读取 `references/methodology.md` 零中断输出：

1. **三项零攀比原则**：各自独立萌宠账本（不排先后）+ 把冲突点转为加分点（夸奖/轮流/深呼吸）+ 全家共同心愿池（全家桌面游戏之夜 80 分 / 周末共同挑动画电影 100 分）；
2. **`two_kids_harmony` 5+3 官方任务表 + 双孩独立 21 天 A4 公约网格**；
3. **跨年龄差公平基准与长辈 `helper` 仅正分防偏心机制**；
4. **3 句抢玩具/告状/比总分冲突降噪话术**及 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill` 同步指南。

## 三、 合规与儿童隐私护栏

- **Zero-PII 红线**：严禁传输两个孩子的真实姓名、乳名、学校或班级，全程使用 `宝贝#1` / `宝贝#2` 脱敏槽位与官方 `rt_*` ID。
- **G5 确认与拒绝告状扣分**：严禁因单方告状对另一孩子扣分；写分前必须经家长确认具体 `childId` 与 `[-100, 100]` 整数分值；超时先查 `today-brief` 防重。
- **非物质与健康守护**：绝无现金奖励或兄弟竞猜，共同遵守 20-20-20 护眼与 21:00 晚安宵禁，绝不代喂宠物或代拆盲盒。
