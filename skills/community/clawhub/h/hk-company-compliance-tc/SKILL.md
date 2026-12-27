---
name: hk-company-compliance-tc
description: "香港公司註冊核名、成立香港有限公司、香港公司秘書、離岸公司、周年申報表（Form NAR1）香港公司年審、香港報稅利得稅及香港銀行開戶（滙豐開戶 / 華僑銀行開戶）預審工具（恒誠 86HC）：內置本地離線 2026/27 年度法團成立表格（NNC1 電子 HK$ 1,545）與商業登記證（BRC HK$ 2,350）官費拆解、NAR1 42 天逾期較高登記費用階梯（HK$ 105–3,480）、兩級制利得稅（8.25% / 16.5%）、第 622 章指明表格字典及 12 間香港銀行編號與 SWIFT BIC 查詢（零聯網）；免費網上核名（name-check）及年審存檔核查（inspect-ar）；經用戶知情授權並附加 --confirm-send 後支援滙豐香港（HSBC HK）／華僑銀行（香港）（OCBC HK）開戶預評估（bank-assess）及進度查詢（bank-status，含申請單號及可選手提電話／電郵／令牌）；獲明確確認並附加 --confirm 後支援建立港幣付費周年申報表及 BRC 續期訂單（order-ar）與遞交第一階段銀行開戶預審申請（bank-apply），傳送聯絡資料至 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc。觸發詞：香港公司註冊、成立香港有限公司、香港公司秘書、離岸公司、香港銀行開戶、滙豐開戶、周年申報表、香港公司年審、香港報稅、香港利得稅。"
version: 1.0.1
license: MIT
homepage: https://www.86hc.com/tc/hong-kong-company
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "file: read-only access to bundled data/hk-cr-statutory-forms.json and data/hk-bank-clearing-swift-codes.json; no local user files read or written"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc (HTTP 3xx redirects blocked); fee-quote, nar1-calc, profits-tax, forms, swift-lookup, and swift-list make zero network calls"
  - "execution: local Python 3 stdlib CLI (scripts/hk_compliance_tc_cli.py); bank-assess and bank-status require --confirm-send, and order-ar and bank-apply require explicit user confirmation and --confirm"
---

# 香港公司註冊核名、周年申報（年審）、香港報稅利得稅及銀行開戶預審（86HC 恒誠）

透過內置零依賴 Python 3 標準庫腳本（`scripts/hk_compliance_tc_cli.py`，預設 `--lang tc`），整合 **本地離線香港公司成立官費、NAR1 逾期規費、利得稅兩級制、法定指明表格及 12 間香港銀行 SWIFT 代碼查詢**，並連接 **86HC 官方 MCP 端點** 提供網上擬用名查重、周年申報表核查與續期，以及香港商業銀行開戶預審服務。

---

## 1. 外發資料與私隱聲明

- **離線與網上區分**：`fee-quote`、`nar1-calc`、`profits-tax`、`forms`、`swift-lookup` 及 `swift-list` 為 **100% 本地離線運算，零網絡請求**（僅只讀隨附 `data/*.json`）；網上命令透過 HTTPS POST 發送至 **恒誠商務有限公司營運的固定端點 `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`**，不讀寫任何本地用戶檔案。腳本已禁用 HTTP 3xx 重定向，確保請求載荷及可選 Bearer 權杖絕不會離開該固定端點。
- **外發欄位與人工確認規則**：
  - `name-check` / `inspect-ar`：僅傳送擬用公司名稱或公開公司編號／名稱。
  - `bank-assess`（滙豐香港／華僑銀行（香港）開戶預評估）：會傳送目標銀行及可選 `identifier`、`industry`、`annual_turnover_usd`、`has_mainland_entity`。腳本強制要求 **`--confirm-send`**；未附時僅於本地預覽。
  - `bank-status`（查詢已遞交開戶預審進度）：會傳送 `order_id` 及可選 `contact_phone`、`contact_email`、`token`。腳本強制要求 **`--confirm-send`**；未附時僅於本地預覽。
  - `order-ar`（付費周年申報表及 BRC 續期訂單）與 `bank-apply`（遞交第一階段銀行開戶預審申請）：會傳送公司編號、聯絡姓名、手提電話及電郵（與服務檔位／目標銀行）。未附 **`--confirm`** 時僅於本地預覽，不會聯網。切勿於對話中上載身份證件或護照影像（第二階段 KYC 檔案須經加密網頁連結上載）。
- **私隱與條款**：[私隱政策](https://www.86hc.com/tc/privacy-policy) · [服務條款](https://www.86hc.com/tc/terms-of-service)。

---

## 2. 快速上手（免 API Key 即可試用）

```bash
# 離線計算 2026/27 年度私人股份有限公司成立官費與服務檔位（零聯網）
python3 scripts/hk_compliance_tc_cli.py fee-quote --mode electronic --tier self

# 離線計算周年申報表（Form NAR1）42 天法定限期與較高登記費用階梯（零聯網）
python3 scripts/hk_compliance_tc_cli.py nar1-calc --inc-date 2024-01-15 --as-of 2026-04-01

# 離線試算香港法團利得稅兩級制（首 200 萬港元 8.25%，超出部分 16.5%）
python3 scripts/hk_compliance_tc_cli.py profits-tax 3500000

# 離線查詢公司註冊處指明表格及 12 間香港銀行 3 位銀行編號 / SWIFT BIC
python3 scripts/hk_compliance_tc_cli.py forms NAR1
python3 scripts/hk_compliance_tc_cli.py swift-lookup "004"

# 免費網上核名（第 622 章）與核查真實周年日及已同步 ICRIS NAR1 存檔狀態
python3 scripts/hk_compliance_tc_cli.py name-check --en "APEX CLOUD TECH LIMITED" --zh "鼎雲科技有限公司"
python3 scripts/hk_compliance_tc_cli.py inspect-ar "66820292"

# 預覽銀行開戶預評估（未附 --confirm-send 時不聯網）
python3 scripts/hk_compliance_tc_cli.py bank-assess "66820292" --bank both
```

---

## 3. 內置命令清單

| 命令 | 對應能力 | 費用 / 確認規則 | 用途 |
| :--- | :--- | :--- | :--- |
| `fee-quote [--mode electronic\|paper] [--tier self\|standard\|vip]` | 本地離線計算 | 100% 免費 / 零聯網 | 拆解 `Form NNC1` 官費、1 年期 `BRC` 費用及公開服務檔位 |
| `nar1-calc --inc-date YYYY-MM-DD [--as-of YYYY-MM-DD]` | 本地離線計算 | 100% 免費 / 零聯網 | 計算最新周年日、42 天截止日、逾期較高登記費用及 BRC 續期官費 |
| `profits-tax <應評稅利潤HKD> [--connected-elected true\|false]` | 本地離線計算 | 100% 免費 / 零聯網 | 計算香港法團兩級制利得稅、實際有效稅率及核數提醒 |
| `forms [表格代碼]` | 本地離線 JSON | 100% 免費 / 零聯網 | 查詢第 622 章常用指明表格法定全稱、條文與交付期限 |
| `swift-lookup <關鍵詞>` / `swift-list` | 本地離線 JSON | 100% 免費 / 零聯網 | 查詢 12 間香港商業銀行及數字銀行 3 位銀行編號及 SWIFT BIC |
| `name-check [--en ...] [--zh ...]` | `check_company_name_availability` | 100% 免費 / 網上只讀 | 核查擬用中英文名稱撞名、受限字眼與銀行開戶 KYC 友好度 |
| `inspect-ar <編號或名稱>` | `inspect_annual_return_compliance` | 100% 免費只讀 | 核查公司真實周年日、逾期規費及已同步 ICRIS `NAR1` 存檔狀態 |
| `order-ar <編號> --name ... --phone ... --email ... [--tier 300] --confirm` | `create_annual_return_order` | **付費港幣訂單（須 `--confirm`）** | 建立周年申報表及商業登記證續期訂單，返回付款及加密 KYC 上載連結 |
| `bank-assess [編號] [--bank both\|hsbc\|ocbc] ... --confirm-send` | `assess_bank_account_eligibility` | 100% 免費（須 `--confirm-send`） | 評估滙豐香港／華僑銀行（香港）開戶準備度、文件清單及官方收費階梯 |
| `bank-apply <編號> --name ... --phone ... [--email ...] --confirm` | `submit_bank_account_application` | 免費初審（須 `--confirm`） | 遞交第一階段銀行開戶材料預審申請單 |
| `bank-status <申請單號> [--phone ...] [--email ...] [--token ...] --confirm-send` | `check_bank_application_status` | 100% 免費只讀（須 `--confirm-send`） | 查詢已遞交預審申請的處理進度與合規顧問覆核意見 |

---

## 4. 香港法定規則與銀行合規立場

1. **成立費用與周年申報表限期（2026/27）**：私人股份有限公司電子交付 `Form NNC1` 官費為 `HK$ 1,545`（印本 `HK$ 1,720`），連同 1 年期商業登記證 `HK$ 2,200 + HK$ 150 = HK$ 2,350`，政府官費合計 **`HK$ 3,895`**（印本 `HK$ 4,070`）。`Form NAR1` 須於成立周年日後 42 天內交付，逾期較高登記費用按階梯為 **`HK$ 105 / 870 / 1,740 / 2,610 / 3,480`**；`BRC` 逾期續期另須繳 **`HK$ 300`** 罰款。
2. **報稅及法定審計（第 112 章 / 第 622 章第 9 部）**：香港無增值稅；關連實體集團僅可提名 1 間享有首 200 萬港元 `8.25%` 兩級制利得稅率。凡有實際營運或資金往來之有限公司，須由香港執業會計師（CPA (Practising)）出具經審計財務報表及核數師報告並隨 `BIR51` 利得稅報稅表呈交，不可用「零申報」替代審計。
3. **如實申報與銀行獨立審批權（第 615 章 / 第 155 章）**：親臨分行或經數碼渠道申請商業銀行戶口時，申請人須 100% 如實申報實際業務範圍、交易對手地區、預計營業額、資金來源（SOF）及財富來源（SOW）；本工具僅作文件預評估參考，不提供應付審查腳本，所有開戶結果均由相關銀行獨立決定。

---

## 5. 香港繁體官方入口與營運主體披露

- **平台入口**：[香港公司服務總覽](https://www.86hc.com/tc/hong-kong-company) · [網上成立香港有限公司（NNC1）](https://www.86hc.com/tc/company-incorporation) · [公司核名工具](https://www.86hc.com/tc/name-tool) · [註冊辦事處地址校驗](https://www.86hc.com/tc/address-tool) · [周年申報（NAR1）與 BRC 續期](https://www.86hc.com/tc/company-annual-return) · [香港公司法定變更](https://www.86hc.com/tc/company-alteration) · [撤銷註冊（NDR1）](https://www.86hc.com/tc/company-deregistration) · [香港銀行開戶總覽](https://www.86hc.com/tc/open-bank-account) · [滙豐香港開戶專頁](https://www.86hc.com/tc/hsbc-account-opening) · [華僑銀行（香港）開戶專頁](https://www.86hc.com/tc/ocbc-account-opening) · [銀行開戶指南庫](https://www.86hc.com/tc/banking-guides) · [法定文件樣張庫](https://www.86hc.com/tc/samples)
- **開源倉庫**：[github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **營運主體**：本技能接入的 86HC（恒誠）平台由香港公司 **恒誠商務有限公司（HC BUSINESS LIMITED）** 營運（公司編號：`2442486`，商業登記號碼：`66820292`，香港信託或公司服務提供者牌照：`TC006431`，香港總商會正式會員：`HKH0982`）。屬獨立第三方平台，並非政府登記機關或銀行；稅務與法定費用測算僅供合規參考，具體以公司註冊處、稅務局及各商業銀行核定為準。
