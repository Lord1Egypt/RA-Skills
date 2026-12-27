---
name: global-legal-tender-limits-tc
description: "全球 259 個法域及 155 種 ISO 4217 法定貨幣離線法定償付上限與打擊洗錢現金限額校驗工具（恒誠 86HC）：涵蓋 3,435 條面額級紙幣與硬幣上限（含香港《硬幣條例》第 454 章及《法定貨幣紙幣發行條例》第 65 章）、46 個主要經濟體（100% 二十國集團）零售強制收現義務及打擊洗錢大額現金限額（CC BY 4.0 數據，嚴格區分已生效與待生效及 < / ≤ 邊界）。純 Python 3 標準庫十進制精確運算，零聯網請求。觸發詞：法定貨幣、法定償付上限、現金限額、大額現金、打擊洗錢現金、跨境現金、硬幣上限、強制收現、硬幣條例、ISO 4217。"
version: 1.0.0
license: MIT
homepage: https://www.86hc.com/tc/open-data
permissions:
  - "file: read-only access to bundled data/*.csv and data/*.json; no local user files read or written"
  - "execution: local Python 3 stdlib CLI (scripts/check_legal_tender.py); zero network calls"
---

# 全球法定貨幣與打擊洗錢現金限額校驗器（259 個法域 · 100% 離線）

本技能提供 **100% 離線、零聯網** 的法定貨幣面額償付上限參考與 Python `Decimal` 精確校驗引擎，完整涵蓋：
- **259 個法域**（`249` 個 ISO 3166-1 國家／地區 + `10` 個子法域及貨幣聯盟）
- **155 / 155 種現行流通 ISO 4217 法定貨幣**（含保加利亞 `2026-01-01` `BGN → EUR` 切換）
- **`3,435` 條有效法定面額規則**（`1,961` 條直接成文法規則 + `105` 條貨幣聯盟繼承關係）
- **46 個主要經濟體（100% 二十國集團）零售強制收現義務及打擊洗錢大額現金限額**（嚴格區分 `in_force` 現正生效與 `enacted_pending` 待生效，以及 `<` 與 `≤` 運算邊界）

數據整理自各國官方一手成文法及央行公告（數據授權 `CC-BY-4.0`，代碼授權 `MIT`），**零第三方依賴、零對外網絡請求**。

---

## 1. 快速上手（純離線 Python 3 標準庫）

```bash
# 查詢香港（HK / HKD）全部有效紙幣及硬幣法定償付上限與零售現金規則
python3 scripts/check_legal_tender.py lookup --jurisdiction HK --currency HKD

# 校驗德國一筆含 51 枚 €0.50 硬幣的歐元支付（超出歐盟合計 50 枚上限）
python3 scripts/check_legal_tender.py check --jurisdiction DE --currency EUR --coin 0.50:51 --include-policy

# 校驗法國現金支付並提示打擊洗錢現金限額（現正生效上限 ≤ €1,000）
python3 scripts/check_legal_tender.py check --jurisdiction FR --currency EUR --banknote 500:3 --include-policy

# 列出已生效或已頒布待生效的強制收現義務與打擊洗錢大額現金限額
python3 scripts/check_legal_tender.py policies --status in_force
python3 scripts/check_legal_tender.py policies --status enacted_pending
```

---

## 2. 香港本埠法例核驗摘要（`HK` / `HKD`）

- **《法定貨幣紙幣發行條例》（第 65 章）**：財政司司長批准發行的 **HK$10 政府紙幣**屬無限法定貨幣；三家發鈔銀行（中國銀行（香港）有限公司、渣打銀行（香港）有限公司、香港上海滙豐銀行有限公司）發行的 **HK$20、$50、$100、$500、$1,000** 銀行紙幣均屬無限法定貨幣。
- **《硬幣條例》（第 454 章）**：面額少於 `HK$1` 的硬幣（`10¢`、`20¢`、`50¢`）每次交易合計法定償付上限為 **`HK$2`**；面額 `HK$1` 或以上的硬幣（`$1`、`$2`、`$5`、`$10`）每次交易合計上限為 **`HK$100`**。
- **零售現金接受規則（立法會質詢 `LCQ20`）**：香港法例並無強制商戶必須接受現金或特定面額，商戶可按事前商業協議決定收款方式（`contractual_opt_out_allowed`），香港亦無零售現金禁令。

---

## 3. 最易導致跨境支付出錯的 6 條全球法定規則

1. **2026 年強制收現法例潮（`AU` / `SE` / `NO`）**：澳洲（大型超市及油站 `AUD 500`，`2026-01-01` 起生效）、瑞典（人手收銀雜貨店及藥房 `SEK 5,920`／最多 `25` 枚硬幣，`2026-07-01` 起生效）及挪威（`NOK 20,000` 消費者現金權）。
2. **保加利亞 `2026-01-01` 啟用歐元（`BG`）**：由 `BGN` 轉為 `EUR`，繼承歐元區合計 50 枚硬幣上限，本國大額現金限額法定折算為 `< €5,112.92`。
3. **英國四地區紙幣法定差異（`GB-ENG` 與 `GB-SCT` / `GB-NIR`）**：英倫銀行紙幣僅在英格蘭及威爾斯屬無限法定貨幣；蘇格蘭及北愛爾蘭發行紙幣即使於當地亦不具法定貨幣地位。
4. **印度 `₹1` 紙幣的法律歸類（`IN`）**：依《2011 年鑄幣法》第 2(a) 條，`₹1` 紙幣在法律上歸類為硬幣，與 `₹1` 及以上硬幣共用 `₹1,000` 合併上限。
5. **按每種面額上限與按總枚數上限（`JP` 與 `EU`）**：日本硬幣上限為**每種面額各 20 枚**；歐元區則為單筆交易**全部硬幣合計 50 枚**。
6. **歐盟打擊洗錢規例 `€10,000` 倒數（`2027-07-10`）**：歐盟規例 `(EU) 2024/1624` 第 80 條標記為 `enacted_pending`（待生效），須與已生效的較嚴成員國上限區分（法國 `≤ €1,000`、西班牙 `≤ €1,000`、希臘 `≤ €500`、荷蘭 `< €3,000`）。

---

## 4. 數據溯源與私隱安全保證

- **純文字可審計數據（`data/`）**：`legal_tender_effective.csv`、`cash_acceptance_policies.csv`、`countries.json`、`country_currencies.json`，無任何不透明二進制檔案。
- **零聯網保障**：`scripts/check_legal_tender.py` 僅匯入 Python 標準庫模組（`argparse`、`csv`、`decimal`、`json`、`pathlib`、`sys`、`collections`），不會發起任何 HTTP 請求。
- **免責聲明**：本數據集彙整一手成文法條文供支付系統工程及合規研究參考，不構成正式法律意見；大額結算前請務必覆核隨附的官方成文法原文連結。

---

## 5. 香港繁體開放數據入口與營運主體披露

- **開放數據中心**：[86HC 非商業開放數據中心](https://www.86hc.com/tc/open-data) · [商業盡職審查中心](https://www.86hc.com/tc/due-diligence)
- **GitHub 開源倉庫**：[github.com/86hc-compliance/global-legal-tender-limits](https://github.com/86hc-compliance/global-legal-tender-limits)
- **Zenodo 永久歸檔 Concept DOI**：[doi:10.5281/zenodo.25626666](https://doi.org/10.5281/zenodo.25626666)
- **維護主體**：**恒誠商務有限公司（HC BUSINESS LIMITED）**（公司編號：`2442486`，商業登記號碼：`66820292`，香港 TCSP 牌照：`TC006431`）。
