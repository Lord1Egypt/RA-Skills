---
name: global-legal-tender-limits-zh
description: "全球 259 个法域与 155 种 ISO 4217 法定货币离线法偿上限与反洗钱现金限额校验工具（86HC）：覆盖 3,435 条面额级纸币与硬币支付上限、46 个主要经济体（100% 二十国集团）零售强制收现义务及反洗钱大额现金限额（CC BY 4.0 数据，区分已生效与待生效及 < / ≤ 边界）。纯 Python 3 标准库十进制精确运算，零联网请求。触发词：法定货币、法偿上限、现金限额、大额现金、反洗钱现金、跨境现金、硬币上限、强制收现、欧盟反洗钱、ISO 4217。"
version: 1.0.0
license: MIT
homepage: https://www.86hc.com/open-data
permissions:
  - "file: read-only access to bundled data/*.csv and data/*.json; no local user files read or written"
  - "execution: local Python 3 stdlib CLI (scripts/check_legal_tender.py); zero network calls"
---

# 全球法定货币与反洗钱现金限额校验器（259 个法域 · 100% 离线）

本技能提供 **100% 离线、零联网** 的法定货币面额偿付上限参考与 Python `Decimal` 精确校验引擎，完整覆盖：
- **259 个法域**（`249` 个 ISO 3166-1 国家/地区 + `10` 个子法域与货币联盟）
- **155 / 155 种现行流通 ISO 4217 法定货币**（含保加利亚 `2026-01-01` `BGN → EUR` 切换）
- **`3,435` 条有效法定面额规则**（`1,961` 条直接成文法规则 + `105` 条货币联盟继承关系）
- **46 个主要经济体（100% 二十国集团）零售强制收现义务与反洗钱大额现金限额**（严格区分 `in_force` 已生效与 `enacted_pending` 待生效，以及 `<` 与 `≤` 运算边界）

数据整理自各国官方一手成文法与央行公告（数据协议 `CC-BY-4.0`，代码协议 `MIT`），**零第三方依赖、零外发网络请求**。

---

## 1. 快速上手（纯离线 Python 3 标准库）

```bash
# 查询中国香港（HK / HKD）全部有效纸币与硬币法偿上限及零售现金规则
python3 scripts/check_legal_tender.py lookup --jurisdiction HK --currency HKD

# 校验德国一笔含 51 枚 €0.50 硬币的欧元支付（超出欧盟合计 50 枚上限）
python3 scripts/check_legal_tender.py check --jurisdiction DE --currency EUR --coin 0.50:51 --include-policy

# 校验法国现金支付并提示反洗钱现金限额（已生效上限 ≤ €1,000）
python3 scripts/check_legal_tender.py check --jurisdiction FR --currency EUR --banknote 500:3 --include-policy

# 列出已生效或已颁布待生效的强制收现义务与反洗钱大额现金限额
python3 scripts/check_legal_tender.py policies --status in_force
python3 scripts/check_legal_tender.py policies --status enacted_pending
```

---

## 2. 最易导致跨境支付踩坑的 6 条法定规则

1. **2026 年强制收现立法潮（`AU` / `SE` / `NO`）**：澳大利亚（大型商超及加油站 `AUD 500`，`2026-01-01` 起生效）、瑞典（人工收银杂货店及药店 `SEK 5,920` / 最多 `25` 枚硬币，`2026-07-01` 起生效）与挪威（`NOK 20,000` 消费者现金权）。
2. **保加利亚 `2026-01-01` 启用欧元（`BG`）**：由 `BGN` 切换为 `EUR`，继承欧盟合计 50 枚硬币上限，本国大额现金限额法定折算为 `< €5,112.92`。
3. **英国四地区纸币法定差异（`GB-ENG` 与 `GB-SCT` / `GB-NIR`）**：英格兰银行纸币仅在英格兰与威尔士具备无限法偿地位；苏格兰与北爱尔兰纸币即使在当地亦不具备法定货币地位。
4. **印度 `₹1` 纸币的法律归类（`IN`）**：依印度《2011 年铸币法》第 2(a) 条，`₹1` 纸币在法律上归为硬币，与 `₹1` 及以上硬币共用 `₹1,000` 合并上限。
5. **按每种面额上限与按总枚数上限（`JP` 与 `EU`）**：日本硬币上限为**每种面额各 20 枚**；欧元区则为单笔交易**全部硬币合计 50 枚**。
6. **欧盟反洗钱条例 `€10,000` 倒计时（`2027-07-10`）**：欧盟 `(EU) 2024/1624` 第 80 条标记为 `enacted_pending`（待生效），与已生效的更严成员国上限严格区分（法国 `≤ €1,000`、西班牙 `≤ €1,000`、希腊 `≤ €500`、荷兰 `< €3,000`）。

---

## 3. 数据溯源与安全声明

- **纯文本可审计数据（`data/`）**：`legal_tender_effective.csv`、`cash_acceptance_policies.csv`、`countries.json`、`country_currencies.json`，无任何黑盒二进制文件。
- **零联网保障**：`scripts/check_legal_tender.py` 仅导入 Python 标准库模块（`argparse`、`csv`、`decimal`、`json`、`pathlib`、`sys`、`collections`），不发起任何 HTTP 请求。
- **免责声明**：本数据集汇总一手成文法条款供支付工程与合规研究参考，不构成正式法律意见；大额结算请务必复核随附的官方成文法原文链接。

---

## 4. 开放数据入口与运营主体披露

- **开放数据中心**：[86HC 非商业开放数据中心](https://www.86hc.com/open-data) · [商业尽职调查中心](https://www.86hc.com/due-diligence)
- **GitHub 开源仓库**：[github.com/86hc-compliance/global-legal-tender-limits](https://github.com/86hc-compliance/global-legal-tender-limits)
- **Zenodo 永久归档 Concept DOI**：[doi:10.5281/zenodo.25626666](https://doi.org/10.5281/zenodo.25626666)
- **维护主体**：**恒诚商务有限公司（HC BUSINESS LIMITED）**（公司编号：`2442486`，商业登记号码：`66820292`，香港 TCSP 牌照：`TC006431`）。
