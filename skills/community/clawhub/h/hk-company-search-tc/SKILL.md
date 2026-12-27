---
name: hk-company-search-tc
description: "香港公司查冊、香港公司註冊處（ICRIS）存檔索引、商業登記證核驗及法定監管牌照名冊工具（恒誠 86HC）：內置本地離線 8 位 BRN / UBI 與舊制 7 位 CR No. 校驗，以及 12 類核心香港法定監管機構公眾紀錄冊目錄查詢（TCSP、SFC、HKMA、MSO、IA 等，零聯網）；網上免 Key 實時檢索 394.3 萬+ 間香港法團、曾用名、註冊辦事處地址及真實 ICRIS 存檔索引；在獲用戶明確確認並附加 --confirm 後，亦支援建立港幣付費 ICRIS 文件影像紀錄或商業信用報告調閱訂單、傳送接收電郵並產生 AlipayHK / Alipay / Stripe 付款連結至 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc。觸發詞：香港公司查冊、公司註冊處、商業登記證、香港商業登記、香港公司、監管牌照、TCSP、ICRIS 查冊、BRN 查詢。"
version: 1.0.1
license: MIT
homepage: https://www.86hc.com/tc/company-search
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "file: read-only access to bundled data/hk-regulatory-authorities.json; no local user files read or written"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc (HTTP 3xx redirects blocked); validate-id and regulator make zero network calls"
  - "execution: local Python 3 stdlib CLI (scripts/hk_search_tc_cli.py); paid order creation (order-filing) requires explicit user confirmation and --confirm"
---

# 香港公司查冊、商業登記證核驗與監管牌照查詢（86HC 恒誠）

透過內置零依賴 Python 3 標準庫腳本（`scripts/hk_search_tc_cli.py`，預設 `--lang tc`），提供 **本地離線法定編號校驗與監管機構名冊查詢**，並直連 **86HC 官方 MCP 端點**（`https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`）：免費檢索 **394.3 萬+** 間仍註冊及已解散香港法團與 **600 萬+** 商業登記紀錄、查閱具備真實條形碼的香港公司註冊處（CR / ICRIS）存檔文件索引，並在用戶明確確認後建立港幣付費官方文件影像紀錄或商業信用報告調閱訂單。

---

## 1. 外發資料與私隱聲明

- **離線與網上區分**：`validate-id` 及 `regulator` 為 **100% 本地離線運算，零網絡請求**（後者僅只讀本技能包隨附的 `data/hk-regulatory-authorities.json`）；其餘網上命令透過 HTTPS POST 發送至 **恒誠商務有限公司營運的固定端點 `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`**，不讀寫任何本地用戶檔案。腳本已禁用 HTTP 3xx 重定向，確保請求載荷及可選 Bearer 權杖絕不會離開該固定端點。
- **傳輸欄位清單**：
  - `search` / `details` / `filings` / `order-status`：僅傳送公司名稱或編號、表格篩選代碼、訂單編號及可選環境變數 `HC86_API_KEY`。
  - `order-filing`（付費調閱）：傳送公司編號、文件代碼或真實條形碼、付款方式與可選接收電郵（`--email`）。未附 `--confirm` 時僅於本地打印待傳輸欄位預覽，不會發起網絡請求。**向外部端點傳送電郵或建立付費訂單前，須先向用戶說明接收方（`86hc.com`）、文件名稱及港幣金額並獲得明確同意。**
- **私隱與條款**：[私隱政策](https://www.86hc.com/tc/privacy-policy) · [服務條款](https://www.86hc.com/tc/terms-of-service)。

---

## 2. 快速上手（免 API Key 即可試用）

```bash
# 本地離線校驗編號（零聯網）：區分 8 位 BRN / UBI、舊制 7 位 CR No.（≤3352767）與非香港公司 F 編號
python3 scripts/hk_search_tc_cli.py validate-id "66820292"
python3 scripts/hk_search_tc_cli.py validate-id "2442486"

# 本地離線查詢香港法定監管機構及持牌名冊目錄（零聯網）
python3 scripts/hk_search_tc_cli.py regulator TCSP
python3 scripts/hk_search_tc_cli.py regulator SFC

# 按中文名、英文名、BRN 或 CR No. 實時搜尋香港公司（免 Key 每日 15 次）
python3 scripts/hk_search_tc_cli.py search "恒誠商務" --limit 5

# 批量查詢 1–10 間香港公司法定檔案（免 Key 每日 3 次；免費註冊 Key 每日 20 次）
python3 scripts/hk_search_tc_cli.py details "66820292" "21318567"

# 查閱公司註冊處（ICRIS）真實存檔文件索引與條形碼（例如周年申報表 Form NAR1）
python3 scripts/hk_search_tc_cli.py filings "66820292" --form NAR1

# 安全預覽付費調閱請求欄位（不附 --confirm 時僅本地預覽、不聯網）
python3 scripts/hk_search_tc_cli.py order-filing "66820292" --doc NAR1
```

> **配額說明**：免 Key 訪客每 IP 每日享有 `15` 次檢索／存檔索引查詢及 `3` 次完整公司詳情查詢；於 [86HC 用戶中心](https://www.86hc.com/tc/user) 免費領取個人 API Key（透過環境變數 `HC86_API_KEY` 傳入）即可提升至每日 `50` 次檢索及 `20` 次完整詳情查詢。

---

## 3. 內置命令清單

| 命令 | 對應能力 | 費用 / 確認規則 | 用途 |
| :--- | :--- | :--- | :--- |
| `validate-id <編號>` | 本地離線腳本 | 100% 免費 / 零聯網 | 校驗 8 位 BRN / UBI、舊制 7 位 CR No. 與 `F`+7 位註冊非香港公司編號 |
| `regulator [關鍵詞]` | 本地離線 JSON | 100% 免費 / 零聯網 | 查詢香港法定監管機構公眾紀錄冊目錄（TCSP、SFC、HKMA、MSO、DPMS、IA 等） |
| `search <關鍵詞> [--limit 5]` | `search_companies` | 共享每日檢索配額 | 按中英文公司名、8 位 BRN 或 7 位 CR No. 檢索公司列表及規範 `/tc/` 連結 |
| `details <id1> [id2 ...]` | `batch_get_company_details` | 每日詳情配額 / 點數 | 單次批量讀取 1–10 間法團中英文法定全稱、編號、曾用名、註冊辦事處地址及存檔摘要 |
| `filings <編號> [--form NAR1]` | `get_company_filings` | 共享每日檢索配額 | 讀取真實 ICRIS 存檔文件索引（`NAR1`、`NNC1`、`ND2A`、`NSC1`、`NM1`、組織章程細則）、條形碼、日期、頁數及港幣費用 |
| `order-filing <編號> --doc <代碼\|條形碼> [--email ...] --confirm` | `create_filing_order` | **付費港幣訂單（須用戶確認 + `--confirm`）** | 建立官方文件影像紀錄或商業信用報告調閱訂單，返回 AlipayHK / Alipay / Stripe 付款連結 |
| `order-status <訂單編號>` | `check_filing_order_status` | 免費只讀 | 查詢訂單進度並取得已簽發 PDF 下載連結 |

---

## 4. 香港法團編號與查冊合規準則

1. **UBI 唯一業務識別碼新制（2023-12-27 起生效）**：舊制 7 位公司編號（CR No.）已於 **2023-12-26 停發於 `3352767`**；自 2023-12-27 起新成立本地公司僅獲發 **8 位商業登記號碼（BRN / UBI）**，切勿將 7 位 CR No. 填作美國 **IRS Form W-8BEN-E（Part I, Line 9b）** 外國稅務識別號。
2. **規範檔案連結規則**：僅輸出接口回傳的規範 Slug 連結（如 `https://www.86hc.com/tc/tencent-holdings-limited` 或 `https://www.86hc.com/tc/brn-70796558`），嚴禁自行拼湊純數字 7 位 CR 連結（會返回 HTTP `404`）。
3. **真實條形碼原則**：嚴禁憑空推斷未同步的 `NAR1`、`NNC1`、`ND2A` 或 `NDR1`，僅展示 `filings` 接口回傳且具備真實 ICRIS 條形碼的官方紀錄。
4. **私隱與法定邊界**：嚴格遵守香港《個人資料（私隱）條例》（第 486 章）及《公司條例》（第 622 章）新查冊安排，僅提供法定公開通訊地址及合規盡職審查指引。

---

## 5. 香港繁體官方入口與營運主體披露

- **平台入口**：[恒誠（86HC）主頁](https://www.86hc.com/tc/) · [香港公司查冊](https://www.86hc.com/tc/company-search) · [商業登記證查冊](https://www.86hc.com/tc/business-registration-search) · [ICRIS 官方文件查冊](https://www.86hc.com/tc/icris) · [商業盡職審查中心](https://www.86hc.com/tc/due-diligence) · [商業信用報告](https://www.86hc.com/tc/credit-report) · [司法機構涉訴查冊](https://www.86hc.com/tc/litigation-search) · [香港監管牌照名冊總覽](https://www.86hc.com/tc/regulator) · [TCSP 持牌人名冊](https://www.86hc.com/tc/regulator/tcsp) · [SFC 公眾紀錄冊](https://www.86hc.com/tc/regulator/sfc)
- **開源倉庫**：[github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **營運主體**：本技能接入的 86HC（恒誠）平台由香港公司 **恒誠商務有限公司（HC BUSINESS LIMITED）** 營運（公司編號：`2442486`，商業登記號碼：`66820292`，香港信託或公司服務提供者牌照：`TC006431`，香港總商會正式會員：`HKH0982`）。屬獨立第三方平台，並非政府登記機關或銀行；查詢結果僅供合規參考，不構成法律或稅務意見。
