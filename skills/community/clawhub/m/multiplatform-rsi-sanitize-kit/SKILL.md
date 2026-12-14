---
name: multiplatform-rsi-sanitize-kit
version: 1.0.0
description: 多平台发稿脱敏与72h数据复盘套件。面向一人公司（OPC）与技术创作者，发稿前 100% 离线拦停本机路径/内网IP/API Key 泄露、量化去除 AI 公报味黑话与无源裸数字；发后 72h 按抖音/小红书/公众号/B站/X/Skill商店分轨阈值自动幂等入账，输出 SCALE/ITERATE/OBSERVING_24H/KILL 止损裁定与下周排期权重处方。
compatibility: workbuddy, skillhub, red-skill, clawhub, agent-skills-v1
---

# 多平台发稿脱敏与 72h 数据复盘套件（`multiplatform-rsi-sanitize-kit`）

> **双闭环定位**：发前 10 秒防社死去水（`publish_sanitize_gate.py`） + 发后 72h 拿数据算账判留存或止损（`rsi_72h_judge.py`），彻底告别“盲目日更内耗”。

## 适用场景

1. **发稿前防安全社死**：写技术复盘、踩坑教程或一鱼多吃图文时，怕把本机用户名路径、私网 IP、API Key、Webhook Secret 或私有项目代号误贴公网；
2. **发稿前去 AI 公报味**：AI 代写草稿满屏“赋能/抓手/重磅/颠覆/总而言之”且堆满没写来源和时间的裸数字，需要 5 秒量化揪出并换成大白话；
3. **发后 72h 数据驱动淘汰**：同时更 5 个以上平台，每周复盘用客观台账算出哪些母题该立刻 **`SCALE`（加权放量）**、哪些该 **`ITERATE`（只换钩子）**、哪些满 72h 无效必须 **`KILL`（止损淘汰）**。

---

## 工作流 A：公开发稿前双保险安检（`publish_sanitize_gate.py`）

```bash
# 1) 扫描单篇草稿或整个待发草稿目录
python3 scripts/publish_sanitize_gate.py --input examples/sample_dirty_draft.md --format markdown

# 2) 叠加你自己的私有敏感词表（如内部项目代号、真名、私有域名，每行 1 个词）
python3 scripts/publish_sanitize_gate.py \
  --input <草稿路径> \
  --custom-deny <你的私有禁词.txt> \
  --format markdown \
  --fail-on blocker
```

- **🔴 `BLOCKED`（退出码 2）**：命中本机路径、内网 IP、明文密钥/连接串或自定义禁词，**严禁发布**，先脱敏并复扫归零；
- **🟡 `WARNING`**：0 安全泄露，但公报黑话密度偏高或存在缺少时间/来源口径的裸数字，按报告中的大白话对照表润色；
- **🟢 `PASS`**：脱敏与去公报化双通过，可安心分发。

---

## 工作流 B：发后 24h / 72h 多端 RSI 幂等复盘与自动裁定（`rsi_72h_judge.py`）

### 第 1 步：填写标准回流台账
复制 `templates/rsi_ledger_template.csv`，将各平台真实读数填入 `channel`、`content_id`、`title`、`hook_type`、`window_hours`、`impressions`、`saves_or_shares`、`likes`、`leads`、`paid_orders`。

### 第 2 步：执行幂等入账与自动裁定
```bash
# 1) 体验内置 6 渠道回流样例（不写盘）
python3 scripts/rsi_72h_judge.py --input examples/sample_rsi_metrics.csv --format markdown

# 2) 持久化到本地幂等 JSONL 账本（重复导入同一条 (channel, content_id, window_hours) 自动去重跳过）
python3 scripts/rsi_72h_judge.py \
  --input <你的本周数据.csv> \
  --ledger ./my_rsi_ledger.jsonl \
  --format markdown \
  --output ./weekly_rsi_report.md
```

### 第 3 步：按五级裁定调整下周内容权重
- **🟢 `SCALE`**：跨过平台放量线或带来真实线索/买单 → 下周排期权重 `+20%` 连追同母题；
- **🟡 `ITERATE`**：满窗有正互动但未破放量线 → 保留母题，只改封面或首句反差钩子再测 1 轮；
- **🔵 `OBSERVING_24H`**：未满 72h（商店未满 7 天）→ **禁止提前误杀**，满窗再终裁；
- **🔴 `KILL`**：满窗低互动且 0 线索/0 转化 → 立刻止损停追，避免重复内耗；
- **⚪ `INSUFFICIENT_DATA`**：曝光基数过小样本不足 → 检查冷启时间/封面而非直接判伪需求。

---

## 随包附赠资产
- `templates/devlog_and_harddata_template.md`：「实战踩坑复盘（Devlog）」与「强反差硬数据拆解」一鱼多吃双爆款骨架模板 + 跨平台字数/标签适配表；
- `rules/platform_thresholds_default.json`：覆盖抖音/小红书/公众号/B站/X/微博/Skill商店 7 大渠道的默认分轨阈值，用户可按账号体量自由调参。

---

## 安全边界与免责声明

- **100% 本地离线**：本套件纯本地处理文本与 CSV/JSONL 台账，**不抓取或自动登录任何第三方内容平台，不绑定任何账号 Cookie，不发起网络请求**。
- **合规声明**：平台默认阈值仅供起步复盘参考，**不承诺内容爆款或流量增长**，最终发布合规性与内容决策由创作者本人负责。
