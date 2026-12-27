# MCP 工具參考

所有工具透過本地 MCP 伺服器（`mcp-server/server.py`）暴露，由 Claude Code 透過 stdio 傳輸層呼叫。全部工具僅使用免費資料來源。

## 工具清單

| 工具 | 資料來源 | 免費依據 | 港股支援 | 頻率限制 | 快取 |
|------|----------|----------|----------|----------|------|
| `run_sql` | yfinance + SQLite | 開源 | 是 | 不適用 | 4h |
| `get_ticker_info` | yfinance | 公開數據 | 是 | 禮貌訪問 | 24h |
| `get_price_history` | yfinance | 公開數據 | 是 | 禮貌訪問 | 1h |
| `get_sec_filings` | SEC EDGAR | 免費官方 API | 否（僅美股） | 10 次/秒 | 24h |
| `get_hkex_disclosures` | HKEX 披露易 | 免費公開訪問 | 是 | 間隔 2 秒 | 4h |
| `get_macro_data` | FRED | 免費官方 API | 不適用 | 120 次/分鐘 | 24h |
| `get_news_signals` | NewsAPI + RSS | 免費額度 | 是 | 100 次/天（NewsAPI） | 30min |
| `fiscal_calendar` | 本地 JSON | 自行維護 | 是 | 不適用 | 靜態 |
| `batch_ticker_info` | yfinance | 公開數據 | 是 | 每次最多 10 檔 | 24h |
| `get_ah_spread` | yfinance | 公開數據 | 是 | 每次最多 10 檔 | 1h |

## 工具詳情

### run_sql
對本地 SQLite 快取資料庫執行任意 SQL 查詢。
- **輸入**：SQL 查詢字串
- **輸出**：JSON 結果集
- **用途**：跨標的複雜篩選、歷史對比

### get_ticker_info
獲取標的靜態資訊（公司概況、產業、市值等）。
- **輸入**：標的代碼（如 `0700.HK`、`AAPL`）
- **輸出**：公司元資料 JSON
- **港股支援**：完整——所有 `.HK` 後綴均可透過 yfinance 解析

### get_price_history
獲取歷史 OHLCV 行情數據。
- **輸入**：標的代碼、週期（1d 至 max）、間隔（1d、1wk、1mo）
- **輸出**：價格記錄 JSON 陣列
- **港股支援**：完整——港股交易日與價格

### get_sec_filings
查詢 SEC EDGAR 美股申報文件。
- **輸入**：美股代碼、文件類型（10-K、10-Q、8-K）、數量
- **輸出**：申報文件元資料與連結 JSON 陣列
- **港股支援**：否——僅限美國證券

### get_hkex_disclosures
抓取 HKEX 披露易平台監管公告。
- **輸入**：港股代碼（如 `0700`）、類別（公告、申報文件）、數量
- **輸出**：公告標題、日期、文件連結 JSON 陣列
- **港股支援**：是——港股首要監管資料來源

### get_macro_data
從 FRED 獲取宏觀經濟時間序列。
- **輸入**：FRED 序列 ID（如 `DGS10` 為 10 年期美債利率、`DEXCHUS` 為 USD/CNY）
- **輸出**：日期-數值觀測 JSON 陣列
- **港股支援**：不適用——宏觀數據為國家級

### get_news_signals
聚合 NewsAPI 與 RSS 訂閱源的新聞頭條。
- **輸入**：查詢關鍵詞（標的或主題）、來源偏好、數量
- **輸出**：標題、來源、時間戳、情緒訊號的 JSON 陣列
- **港股支援**：是——NewsAPI 覆蓋全球英文新聞

### fiscal_calendar
查詢主要港股公司的財年截止日。
- **輸入**：標的代碼（如 `0700.HK`）
- **輸出**：財年截止月份、財季映射 JSON
- **港股支援**：是——覆蓋 15+ 家主要港股公司

### batch_ticker_info
一次呼叫高效獲取多檔標的資訊。
- **輸入**：標的代碼陣列（最多 10 個）
- **輸出**：以代碼為鍵的 JSON 物件
- **港股支援**：是——支援美股 + 港股混合批量

### get_ah_spread
計算兩地上市公司的 A 股對 H 股溢價/折讓價差。
- **輸入**：H 股代碼（如 `0700.HK`）或 A 股代碼
- **輸出**：AH 價格、溢價/折讓百分比、最後更新時間的 JSON
- **港股支援**：是——南向通資金流分析的核心功能
