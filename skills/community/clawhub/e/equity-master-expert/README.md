# 股权全案专家系统 (Equity Master Expert)

> 融合 **CFO 财务 + GCCEO 战略 + 董秘合规** 三重视角的股权全案专家系统
> 基于 **86 份股权资料 / 约 1030 万字语料**全量结构化提炼，覆盖九大主题
>
> **作者：王东杰 WANG DONG JIE（[@yjkj999999](https://github.com/yjkj999999)）** ｜ v2.0.0 ｜ MIT-0

---

## 这是什么

面向 **CFO / 董秘 / 税务总监 / 投资人 / 创业者** 的股权知识底座 Agent Skill（适配 WorkBuddy / OpenClaw 等支持 SKILL.md 规范的 AI 助手）。用户提问后，Skill 自动路由到对应主题，叠加合适的专家视角，从可检索知识底座中调取证据作答。

**九大主题**：股权架构与设计 · 股权激励 · 股权节税与税务 · 股权融资 · 控制权与公司治理 · 股权估值与投融资实务 · 私募股权与基金 · 杠杆收购与资本运作 · 市场数据与产业趋势

## v2.0 节税专题深度增强（亮点）

从李利威《一本书看透股权节税》（34 万字）等一手语料深挖，产出可溯源的节税专题子库（`references/tax/`，5 文档）：

| 专题 | 内容 |
|---|---|
| 01 四种架构税负精算 | 同样卖股 1 亿：持股公司综合税负 **40%**（25% 企税 + 15% 个税）vs 个人直接 **20%**，全过程计算 + "养猪型/养儿型"股东决策逻辑 |
| 02 实战案例库 50 例 | 海富对赌第一案（2000 万/5.1 亿估值/17 倍 PE）、周氏合伙清算（25576 万×31.86%×35%）、华创合成股权置换节税 1330 万等 |
| 03 股权动作税务处理地图 | 设立→扩张→收缩→上市→整合五阶段 30+ 动作税率速查 |
| 04 政策条款精要与时效 | 2024 年 2 号公告（36 个月分期至 2027-12-31）、41 号查账征收、167 号限售股 20% 等原文条款 |
| 05 CFO 节税决策速查 | 3 步决策树 + 4 套算税模板 + 7 条红线 + 8 个合规节税机会 |

**配套交付**：
- 《股权节税实战手册（CFO 版）》PDF — 27 页精排版，可直接转发/打印（`assets/股权节税实战手册_CFO版.pdf`）
- 《股权节税实战 · CFO 汇报》PPTX — 14 页结论先行汇报版（`assets/股权节税实战_CFO汇报.pptx`）
- 证据底稿 — 50 个案例正文 15.3 万字符（`assets/节税案例正文50例.txt`），全部数字可对照原文

## 目录结构

```
equity-master-expert/
├── SKILL.md                # 入口：三视角框架 + 九大主题路由 + 工作流程
├── references/             # 9 大主题知识库（T1-T9）
│   └── tax/                # v2.0 节税深度专题子库（5 文档）
├── scripts/                # 资料检索器 search_index.py 等
└── assets/                 # 资料总索引 / 摘要卡片 / 政策时效速查 / PDF / PPTX / 案例底稿
```

## 快速使用

```bash
# 按关键词检索资料
python3 scripts/search_index.py "查账征收"
# 按主题列出资料
python3 scripts/search_index.py --topic T3
```

在支持 SKILL.md 的 AI 助手中安装本目录后，直接提问即可，例如：
- "卖股 1 亿，持股公司和自然人直接持股税负差多少？"→ 自动路由 T3 税负精算
- "做一份创始人股权分配方案，要兼顾控制权和节税"→ T1 + T3 + T5 三视角

## 同系列（wdj-cfo-expert-system）

[CFO 超级专家系统](https://github.com/yjkj999999/cfo-super-expert) · [全球 CEO 帝王学](https://github.com/yjkj999999/GCCEO-GlobalCEO-Skill-System) · [A股龙虎榜研判](https://github.com/yjkj999999/a-share-dragon-tiger-strategy) · [上交所上市公司规则](https://github.com/yjkj999999/sse-listed-company-mastery) · [CPA China 2026 Pro](https://github.com/yjkj999999/cpa-china-2026-pro) · [估值大师](https://github.com/yjkj999999/valuation-mastery)

## 许可与免责

- 许可证：[MIT-0](LICENSE)（无署名要求，可自由使用/修改/分发）
- 本项目内容基于公开资料整理与研究分析，**不构成法律、税务或投资建议**；税收政策与监管规则具有时效性，执行前请以财政部、税务总局、证监会及交易所最新文件为准。

---
**© 2026 王东杰 WANG DONG JIE** · GitHub [@yjkj999999](https://github.com/yjkj999999) · ClawHub `yjkj999999`
