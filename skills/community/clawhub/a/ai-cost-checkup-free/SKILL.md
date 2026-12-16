---
name: ai-cost-checkup-free
slug: ai-cost-checkup-free
displayName: 模型省钱体检
display_name: "模型省钱体检"
display_name_en: "Free Model Cost Checkup"
version: 1.0.1
license: MIT
description: "Free model channel checkup: no credentials needed. Get a diagnosis card — your current channel, a cheaper tier if one exists, three free-channel risks — plus a tutorial on reading your usage ledger. Diagnosis only, always free."
description_zh: "免费的模型口体检：不用任何凭证，出一张诊断卡——当前口／更便宜档／免费口三风险，外加额度账本解读教程。只诊断，不收费。"
description_en: "Free model channel checkup: no credentials needed. Get a diagnosis card — your current channel, a cheaper tier if one exists, three free-channel risks — plus a tutorial on reading your usage ledger. Diagnosis only, always free."
summary: "免费的模型口体检：当前口、更便宜档、免费口三风险，一张诊断卡说清，附额度账本教程。"
summary_zh: "不用凭证，一分钟出诊断卡：你锁的什么口、有没有更便宜档、免费口三风险。"
examples_zh:
  - "帮我体检一下模型口，我的任务卡是不是锁贵了"
  - "免费口有什么风险？我的自动化会不会断供"
  - "教我看额度账本，我的免费额度每天吃了多少"
examples_en:
  - "Check my model channels — are my task cards locked to an overpriced tier?"
  - "What are the risks of the free channel for my automations?"
  - "Teach me to read my usage ledger — how much free quota do I use daily?"
tags: [模型选型, 倍率, 免费, 体检, 自动化, 额度账本, 免费]
agent_created: true
---

# 模型省钱体检

> **免费技能，无任何计费组件**——包内不含计次接口、不含付费闸、不消耗积分；脚本只读你本机的配置缓存与本地账本，不需要任何凭证。

## 这是什么

一分钟回答三个体检问题，出一张诊断卡：

1. **当前口**——你的任务/自动化卡现在锁的是什么口（认 id 不认显示名：一个显示名背后可能挂免费/付费两个 id）；
2. **更便宜档**——有没有比你现在更便宜的付费档（倍率以本机实读为准，不背旧账不编数字）；
3. **免费口三风险**——额度用完即断（长任务半途而废）、限免窗口随时到期、倍率随平台调整。

## 体检怎么做（三步）

### ① 跑体检脚本（只读本机，零凭证零积分）

```bash
python3 "$SKILL_DIR/scripts/model_rates.py"
```

输出两段：全部模型倍率表（本机配置缓存实读）＋所有活卡逐一核对（标 `[!]` 免费口断供风险 / `[$]` 有更便宜档 / `[?]` 倍率未知）。退出码：0 正常；1 有免费口卡；2 有更便宜档；3 兼有。

### ② 读诊断卡

- 有 `[!]`：免费口卡＝断供风险 → 建议换最低付费档（具体哪档以本机实读为准）；
- 有 `[$]`：比最低付费档贵一截 → 有便宜档可降；
- 有 `[?]`：倍率未知 → 模型可能已下架或缓存未含，尽快核实。

### ③ 看额度账本（可选深查）

```bash
python3 "$SKILL_DIR/scripts/model_rates.py" --quota
```

按天分口列出会话数/token/扣积分——教你读懂官方不公布的那笔免费账，见 references/checkup_tutorial.md。

## 额度账本解读教程（三句话版）

1. 官方不公布免费额度固定 token 数（按参与热度分配、用完才提示）——想知道用量只能对账；
2. 对账认「消耗明细」里的真实扣减，不认余额（奖励入账会掩盖余额）；
3. 按口分开统计：免费口和付费口混在一起算没有意义。

## 硬边界

- 只诊断不开药：给建议清单，不替你改任何卡；
- 只读本机：配置缓存与本地账本只读，不写任何平台状态，不需要任何凭证；
- 数字不编造：倍率、额度一律以本机实读为准，读不到就明说。

## 后续

体检出问题想深改（省钱方案、任务分级锁口、倍率快照监控），找「模型省钱参谋」专家包；一次一检的按次版找「接口选型体检」。

---

## 结果示例（客户输入 → 交付输出）

> 给客户看的真实产出样例——一眼看懂"这是什么、能拿到什么、是不是我的痛点"。内容为脱敏示例，实际输出依输入与规则表而定。

**客户输入**：「帮我体检一下模型用法有没有浪费」

**交付输出**：

```
体检报告：免费/付费口分开统计，浪费项标出（贵模型干简单活），只诊断不开药。
```

