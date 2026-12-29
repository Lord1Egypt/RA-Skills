---
name: family-pet-habits
display_name: "积分宠物记 – 3–12 岁儿童习惯养成、A4 打卡板与电子宠物"
display_name_en: "Family Pet Habits – Kids 4:1 Habit Builder, Printable A4 Board & Virtual Pets"
version: "1.3.0"
author: "积分宠物记 Family Pet"
description: "积分宠物记（Family Pet Habits）官方旗舰儿童习惯养成技能：面向 3–12 岁儿童与多孩家庭，提供 6 套零隐私 4:1 正向习惯方案包、21 天可打印 A4 冰箱打卡板、96 只基础萌宠与 59 只限定特别伙伴预览，以及已授权家庭今日简报、G5 确认式轻打卡与周末 7 日周报复盘。内置零依赖 Python 3 CLI 与原生 Streamable HTTP MCP，支持离线表格降级。"
description_zh: "面向 3–12 岁儿童家庭的旗舰习惯养成技能：覆盖作业自律、早睡自理、二胎和平、寒暑假控屏、番茄钟专注与运动护眼 6 套官方方案，支持免登 CLI/MCP 方案匹配、21 天 A4 打卡板与确认式家庭轻打卡。"
description_en: "Flagship kids habit-building skill for ages 3–12: matches 6 official zero-PII 4:1 positive habit packs, generates 21-day printable A4 fridge boards, previews 96 base + 59 limited virtual pets, and supports G5-confirmed check-ins & weekend 7-day weekly reviews via bundled stdlib CLI or Streamable HTTP MCP."
examples_zh:
  - "一年级孩子每天放学写作业磨蹭到九点半，帮我匹配官方 4:1 习惯方案并生成 21 天 A4 冰箱打卡板"
  - "放寒暑假孩子总抱平板刷短视频还赖床，制定一套非对抗屏幕契约和 20-20-20 护眼作息表"
  - "家里大宝二宝天天抢玩具吵架告状，给一套零攀比的二胎和平互助共养方案和家庭心愿池"
  - "看看 96 只基础萌宠和 59 只限定盲盒里，柴犬豆豆、橘猫团子和布偶雪球分别适合哪种性格的孩子"
  - "查询已授权家庭今日脱敏习惯简报，经我确认后给宝贝#1记录 rt_0 按时完成作业 +15 分，并做近 7 天周报复盘"
examples_en:
  - "Match an official 4:1 positive habit plan and 21-day printable A4 fridge board for a Grade 1 child who stalls on homework"
  - "Create a vacation screen-time balance pact with 20-20-20 eye-care breaks and outdoor rope-skipping habits"
  - "Design a non-competitive two-kids sibling cooperation plan with independent pet spaces and shared family wishes"
  - "Preview starter virtual pets (Shiba Doudou, Orange Cat Tuanzi, Ragdoll Xueqiu) and 59 limited companion blindboxes"
  - "Check today's anonymized family brief, confirm before logging +15 points for rt_0, and generate a 7-day weekend review"
metadata:
  openclaw:
    emoji: "🐾"
    requires:
      bins:
        - python3
---

# 积分宠物记（Family Pet Habits）—— 3–12 岁儿童 4:1 习惯养成旗舰技能

本技能是 **积分宠物记（Family Pet Habits）** 在 ClawHub（`@clip2md/family-pet-habits`）的官方旗舰总入口，统一覆盖 **6 套官方零隐私习惯方案包**、**21 天可打印 A4 无屏打卡板**、**96 只基础萌宠 + 59 只限定特别伙伴预览** 以及 **已授权家庭轻管护**，支持**双模式无缝执行**：

- **模式 A（在线实时模式）**：通过内置零依赖 Python 3 CLI（`scripts/family_pet_cli.py`）或原生 Streamable HTTP MCP（`https://pet.clip2md.cn/mcp` / `https://pet.clip2md.cn/mcp/oauth`）调用 6 个官方工具；
- **模式 B（免登录离线降级模式）**：当用户未配置网络或尚未绑定家庭时，严格依据 `references/methodology.md` 零中断交付完整的 4:1 正向习惯结构表、21 天 A4 周历打卡清单与亲子降噪话术，绝不伪造真实家庭积分余额或太阳码。

---

## 一、 模式 A1：内置零依赖 Python 3 CLI（`scripts/family_pet_cli.py`）

仅依赖 Python 3 标准库，无需安装任何第三方 `pip` 包。默认连接 `https://pet.clip2md.cn/mcp`（可通过 `FAMILY_PET_BASE_URL` 覆盖）；凭证保存于 `~/.family-pet/credentials.json`（可通过 `FAMILY_PET_HOME` 覆盖，目录 `0700`、原子文件 `0600`）。

### 1.1 免登录公域规划命令（无需凭证，即装即用）

```bash
# 1) 零隐私匹配 6 套官方 4:1 习惯方案包
python3 scripts/family_pet_cli.py recommend-plan \
  --pain-point "一年级写作业磨蹭" --age-group 6-8 --child-count 1 --json

# 2) 生成 21 天可打印 A4 冰箱打卡板（theme: colorful / minimal）
python3 scripts/family_pet_cli.py printable-board \
  --plan-pack-id grade1_homework --theme colorful --json

# 3) 预览 96 只基础萌宠与 59 只限定特别伙伴盲盒
python3 scripts/family_pet_cli.py preview-pets --category all --json
```

### 1.2 安全凭证配置（严禁命令行明文传参，仅限 `stdin`）

```bash
# 仅支持 --token-stdin（直接传 --token 会被本地拦截并以退出码 2 拒绝）
printf '%s' "$FAMILY_PET_TOKEN" | python3 scripts/family_pet_cli.py auth set --token-stdin

# 查看凭证状态（仅展示脱敏掩码与 0600 权限，绝不输出明文）
python3 scripts/family_pet_cli.py auth status --json

# 清理本地凭证
python3 scripts/family_pet_cli.py auth clear --json
```

### 1.3 已授权家庭轻管护命令（含 G5 本地护栏）

```bash
# 查询今日脱敏打卡进度（宝贝#1 / 宝贝#2、可用积分、连胜天数、护盾、待拆盲盒）
python3 scripts/family_pet_cli.py today-brief --json

# 记录习惯积分（G5 铁律：必须经家长口头确认后显式传 --yes，且严禁任何儿童隐私 PII）
python3 scripts/family_pet_cli.py checkin \
  --task-id rt_0 --amount 15 --reason-code homework_on_time --yes --json

# 拉取近 7 天家庭习惯周报诊断与断签保护盾建议
python3 scripts/family_pet_cli.py weekly-review --days 7 --json
```

---

## 二、 模式 A2：原生 Streamable HTTP MCP 接入

支持 Streamable HTTP MCP（协议版本 `2025-03-26`，兼容 JSON 与 SSE 响应）的客户端可直接配置：

- **公域免登录端点**：`https://pet.clip2md.cn/mcp`（开放 `recommend_habit_plan`、`generate_printable_board_kit`、`preview_pet_companions`）
- **OAuth 2.1 授权端点**：`https://pet.clip2md.cn/mcp/oauth`（支持 RFC 7591 DCR + PKCE `S256`，申请 `family:read family:checkin` 权限；亦兼容手动 `fpet_wb_...` Bearer 令牌）
- **官方接入指南**：`https://pet.clip2md.cn/guides/ai-parenting-mcp-skill`

---

## 三、 模式 B：零登录离线结构化降级 SOP

当工具不可用、网络受限或用户尚未授权家庭时，立即切换至离线交付流程（严禁中断对话或虚构余额）：

1. 读取 `references/methodology.md`，按年龄与痛点匹配 6 套官方方案包之一（`grade1_homework`、`kinder_bedtime`、`two_kids_harmony`、`vacation_self_discipline`、`focus_booster`、`sports_eyecare`）；
2. 输出包含官方 `rt_*` 任务 ID、单次分值与 4:1 正向引导话术的结构化习惯表；
3. 输出 21 天 A4 周历打卡网格（周一至周日 `□` + 第 1/2/3 周里程碑 + 非物质亲子心愿栏）；
4. 附上官方指南链接 `https://pet.clip2md.cn/guides/ai-parenting-mcp-skill`，说明后续开启在线模式可同步至家庭端并解锁 `1240×1754` 纯白底省墨彩绘版。

---

## 四、 核心方法论与周末 7 日复盘 SOP

### 4.1 行为心理学 4:1 正负激励黄金比
- 每 **4 次** 具体可观察的正向微行为即时肯定，最多搭配 **1 次** 温和可预期的边界提醒；
- 绝不使用现金红包、博彩抽奖或兄弟姐妹横向排行榜；全部兑换项坚持**非物质亲子自主权心愿**（如周末公园骑行、睡前多讲一个故事、全家桌面游戏之夜、免做一次小家务券）。

### 4.2 周末 7 日周报复盘 SOP（防范周五→周末连胜断崖）
1. 建议家长固定在 **每周六早 09:00 或周日晚 20:00** 执行 `weekly-review`（或调用 `get_weekly_parent_diagnosis`）；
2. 核对近 7 天打卡次数、正向累计积分、当前连胜天数与 `streakShields`（断签连胜保护盾）余量；
3. 若 `streakShields == 0` 或周末有出游安排，提醒家长带孩子在家庭端补领保护盾并启用弹性低门槛任务（如阅读 `rt_3`），严禁因生病或出行清零挫伤信心；
4. 复盘下周最容易卡壳的 1 项习惯，微调启动脚手架而非直接扣分加码。

---

## 五、 G5 写入确认与 Zero-PII 儿童隐私红线

1. **Zero-PII 铁律**：严禁向 CLI、MCP 或云端传入儿童真实姓名、小名、学校名、年级班级、手机号、身份证号、住址或照片；家庭成员统一使用脱敏槽位 **`宝贝#1` / `宝贝#2`**，任务统一使用 `references/methodology.md` 中的官方 `rt_*` ID 与预设英文 `reasonCode`（如 `homework_on_time`、`bedtime_on_time`、`sibling_coop`）。
2. **G5 写入前二次确认**：在执行 `checkin --yes` 或调用 `record_habit_checkin` 前，**必须先向家长确认**目标脱敏槽位（多孩家庭务必确认对应 `childId`，防止串分）、任务 ID 与单次整数分值（严格限制在 `[-100, 100]` 且不为 0；照护帮手 `helper` 角色仅支持正向加分）。若遇网络超时，重试前先调用只读 `today-brief` / `get_family_today_brief` 核对积分是否已入账，禁止盲目重复提交。
3. **本地离线硬拦截（退出码 2）**：`family_pet_cli.py checkin` 会在发出任何网络请求之前校验 `--yes`、分值范围及敏感 PII 正则，任一违规立即以退出码 `2` 中止。
4. **绝不代喂宠物与代拆盲盒**：连接器与 CLI 仅做轻量习惯规划与记录，把喂养电子萌宠和开启 59 只限定伙伴盲盒的情感惊喜完整留给孩子在家庭端亲手完成，并配合 **21:00–07:00 晚安宵禁**与 **20-20-20 护眼休息**守护视力与作息。
