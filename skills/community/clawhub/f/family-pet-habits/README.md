# Family Pet Habits (`@clip2md/family-pet-habits`) — 积分宠物记官方 ClawHub 旗舰技能

**积分宠物记（Family Pet Habits）** 面向 ClawHub、OpenClaw、Claude Code 与 Codex 的官方 3–12 岁儿童习惯养成旗舰技能。内置**零第三方依赖 Python 3 CLI**，同时支持**原生 Streamable HTTP MCP**与**离线结构化表格降级**。

Official flagship skill for **Family Pet Habits** on ClawHub, OpenClaw, Claude Code, and Codex. Built around 4:1 positive reinforcement, Zero-PII child privacy guardrails, 6 official habit packs, 21-day printable A4 fridge boards, and 96 base + 59 limited virtual pet companions. Ships with a zero-dependency Python 3 stdlib CLI and native Streamable HTTP MCP support.

---

## 核心能力 / Key Capabilities

- **6 套官方零隐私习惯方案（6 Official Zero-PII Packs）**：精准覆盖一年级作业自律（`grade1_homework`）、幼小衔接早睡（`kinder_bedtime`）、二胎和平共处（`two_kids_harmony`）、寒暑假控屏自律（`vacation_self_discipline`）、小学生番茄钟专注（`focus_booster`）与运动护眼健康（`sports_eyecare`）。
- **21 天无屏 A4 冰箱打卡板（21-Day Printable A4 Board）**：支持极简省墨黑白网格（`minimal`）与 `1240×1754` 纯白底省墨萌宠彩绘版（`colorful`），白天纸面涂星护眼，晚间/周末集中同步喂宠。
- **零依赖 Python 3 CLI + 原生 Streamable HTTP MCP**：免登录即可执行 `recommend-plan`、`printable-board`、`preview-pets`；配置本地 `0600` 凭证后支持 `today-brief`、`checkin --yes`（含 G5 确认与本地 Zero-PII 预检）及 `weekly-review` 7 日周报复盘。
- **合规安全与儿童保护（Safety & Child Privacy）**：坚持 4:1 正负激励比与非物质亲子心愿（零现金、零博彩、零兄弟攀比），统一使用 `宝贝#1` / `宝贝#2` 脱敏槽位，配合 21:00–07:00 晚安宵禁与 20-20-20 护眼休息。

---

## 快速安装 / Installation

```bash
clawhub install clip2md/family-pet-habits
```

也可直接将本目录复制到对应 AI 编程/办公助手技能路径：
- **Claude Code**：`~/.claude/skills/family-pet-habits`
- **Codex**：`~/.codex/skills/family-pet-habits`
- **OpenClaw**：`./skills/family-pet-habits`

---

## 快速上手 / Quickstart

### 1. 免登录即时体验（无需令牌）

```bash
# 匹配官方 4:1 习惯方案
python3 scripts/family_pet_cli.py recommend-plan \
  --pain-point "一年级写作业磨蹭" --age-group 6-8 --json

# 生成 21 天可打印 A4 打卡板
python3 scripts/family_pet_cli.py printable-board \
  --plan-pack-id grade1_homework --theme colorful --json

# 预览 96 只基础萌宠与 59 只限定特别伙伴
python3 scripts/family_pet_cli.py preview-pets --category all --json
```

### 2. 配置本地凭证与已授权家庭轻管护

```bash
# 仅允许通过 stdin 安全写入凭证（0700 目录 / 原子 0600 文件）
printf '%s' "$FAMILY_PET_TOKEN" | python3 scripts/family_pet_cli.py auth set --token-stdin
python3 scripts/family_pet_cli.py auth status --json

# 查看今日脱敏进度、确认式记分与近 7 天周末周报
python3 scripts/family_pet_cli.py today-brief --json
python3 scripts/family_pet_cli.py checkin --task-id rt_0 --amount 15 --reason-code homework_on_time --yes --json
python3 scripts/family_pet_cli.py weekly-review --days 7 --json
```

### 3. 原生 Streamable HTTP MCP 接入

- 公域免登录端点：`https://pet.clip2md.cn/mcp`
- OAuth 2.1 授权端点：`https://pet.clip2md.cn/mcp/oauth`
- 官方文档与配置指南：`https://pet.clip2md.cn/guides/ai-parenting-mcp-skill`

---

## 许可协议 / License

`MIT-0` — 项目主页：`https://pet.clip2md.cn`
