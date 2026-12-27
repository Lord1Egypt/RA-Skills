<div align="center">

# 📈 CC Fintech Research Toolkits

**免費股票研究 Agent —— 覆蓋美股 · 港股 · 中概股的機構級分析，零訂閱成本**

[![GitHub Stars](https://img.shields.io/github/stars/fredtai/Fintech-research?style=social)](https://github.com/fredtai/Fintech-research/stargazers)
[![Version](https://img.shields.io/badge/version-2.2.0-blue.svg)](https://github.com/fredtai/Fintech-research/releases)
[![100% Free](https://img.shields.io/badge/cost-%240-brightgreen.svg)](#-資料來源--永遠免費)
[![Zero Dependency Core](https://img.shields.io/badge/dependencies-stdlib%20core-brightgreen.svg)](scripts/)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-native-blueviolet.svg)](#-快速開始)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](#-授權條款)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

---

## ✨ 這是什麼？

**CC Fintech Research Toolkits** 把 Claude Code 變成一位專業的股票研究 Agent，覆蓋**全球市場**——美股（AAPL、NVDA、TSLA）、港股（0700.HK、9988.HK）與 A 股通——全部透過統一介面完成。

> 🎯 **數據先行、估值就緒、通俗易懂。** 真實行情透過本地免費的 MCP 伺服器自動流入；機構級估值引擎（DCF、反向 DCF、EPV、EVA、蒙地卡羅）與財報品質掃描器（Beneish M-Score、Altman Z-Score）完成分析——每個結論都附上面向非專業讀者的通俗解讀。

### 為什麼做這個？

市面上的股票研究工具大多在以下三者之間被迫取捨：

| 常見工具 | 問題 |
|----------|------|
| 付費終端（Bloomberg、FactSet） | 昂貴、僅企業可用、學習曲線陡峭 |
| 純 Prompt 技能包 | 沒有真實數據——AI 要麼編造數字，要麼讓你手動貼上 |
| 網頁看板 | 無工作流整合、無論點追蹤、不可復現 |

本專案消除了這個取捨：**真實數據 + 機構級方法 + 零成本**，完全自託管。

---

## 🚀 快速開始

### 從 GitHub 安裝

```bash
git clone https://github.com/fredtai/Fintech-research.git
cd Fintech-research
pip install -r requirements.txt
claude
```

在 Claude Code 中執行 `/mcp` 確認本地伺服器已連線，然後從 `/probe AI us` 開始。

### 從 ClawHub 安裝

```bash
clawhub install fredtai/fintech-research
# 或
npx clawhub@latest install fredtai/fintech-research
```

### 30 秒演示

```
你:     /dive 0700.HK

Claude: [透過本地 MCP 獲取真實數據 → 執行分析 → 輸出訊號塊]
        ╔══════════════════════════════════════════╗
        ║  Signal: BULLISH · 評分 8.2/10 · 高置信 ║
        ╚══════════════════════════════════════════╝
        ## 普通投資者解讀
        簡單說：你以 12 倍本益比買入一家年增 15% 的公司——
        相當於半價買到優質資產……
```

---

## 🏗️ 架構

```
┌────────────────────────────────────────────────────────────────────┐
│                        你（Claude Code）                          │
│     /probe      /dive      /track      /landscape      /value      │
└──────────────────────────────┬─────────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │   命令調度層          │  .claude/commands/*.md
                    │  + 技能庫            │  community-skills/（24 個）
                    └──────────┬────────────┘
                               │
              ┌────────────────┼─────────────────────┐
              │                │                     │
     ┌────────▼───────┐ ┌──────▼────────┐  ┌─────────▼────────┐
     │  本地 MCP       │ │  估值引擎     │  │  財報品質        │
     │  數據伺服器      │ │  (純標準庫)  │  │  掃描器          │
     │  (免費數據源)    │ │               │  │  (純標準庫)      │
     └────────┬───────────┘ └─────────────┘  └──────────────────┘
              │
     ┌────────┴──────────────────────────────────────────┐
     │  yfinance │ SEC EDGAR │ HKEX │ FRED │ NewsAPI/RSS   │  100% 免費
     └───────────────────────────────────────────────────────┘
                               │
                    ┌───────────▼────────────┐
                    │  SQLite 快取 (TTL)     │  行情 1h / 基本面 4h
                    └────────────────────────┘
```

**設計原則：** MCP 層保持輕量（取數 → 截斷行數 → 快取），重分析全部放在零依賴的標準庫腳本中，所有輸出都截斷並預聚合以控制 Token。

---

## 📋 命令參考

| 命令 | 用途 | 範例 |
|------|------|------|
| `/probe` | 主題發現、篩選、點子生成 | `/probe AI us`、`/probe EV hk` |
| `/dive` | 單票深度基本面分析 | `/dive AAPL`、`/dive 0700.HK` |
| `/track` | 組合監控、論點驗證、觀察清單 | `/track NVDA`、`/track`（清單） |
| `/landscape` | 中美港宏觀分析 | `/landscape global` |
| `/value` | 機構級估值引擎 | `/value dcf 0700.HK`、`/value reverse AAPL` |

所有命令支援 `--depth quick|balanced|deep`（Token 控制），支援**美股代碼**、**`.HK` 港股代碼**與 **AH 股對**。

---

## 🧮 估值引擎（`scripts/valuation.py`）

零依賴 Python（僅標準庫）。可獨立執行，也可透過 `/value` 呼叫：

| 方法 | 回答什麼問題 |
|------|-------------|
| **三情景 DCF** | 機率加權公允價值（牛 25% / 基準 50% / 熊 25%），含成長率衰減與稀釋 |
| **反向 DCF** ⭐ | *當前股價已經隱含了多少成長？*——機構最有價值的一個習慣 |
| **EPV** | Greenwald 獲利能力價值——如果公司從今天起不再成長，值多少錢？（護城河測試） |
| **EVA** | ROIC 是否大於 WACC？成長是在創造價值還是毀滅價值？ |
| **蒙地卡羅** | 不確定性高時，給出 P10–P90 的公允價值分佈 |
| **PVGO** | 股價中有多少是在為未來成長付費，多少是對現有業務的定價 |
| **Kelly-lite** | 根據上行/下行不對稱性給出倉位參考 |

```bash
python3 scripts/valuation.py --demo   # 完整範例，含通俗解讀
```

## 🔍 財報品質掃描（`scripts/forensic.py`）

在**買入之前**識別利潤操縱與財務困境：

| 檢查項 | 檢測器 |
|--------|--------|
| **Beneish M-Score** | 8 變數統計模型檢測利潤操縱（M > −1.78 為預警） |
| **Altman Z-Score** | 5 變數破產預測（Z < 1.81 為危險區） |
| **盈利品質** | 經營現金流 vs 淨利——真金白銀還是帳面利潤？ |
| **紅旗清單** | 應收增速超收入、毛利率下滑、資產「變軟」 |

輸出 **A/B/C/D 可信度評級** + 通俗解釋。

```bash
python3 scripts/forensic.py --demo-healthy        # → A 級
python3 scripts/forensic.py --demo-manipulative   # → D 級 🚨
```

---

## 📡 標準化輸出：Signal Block（訊號塊）

全部 24 個技能共享同一輸出契約——機器可讀**且**人可讀：

```
╔══════════════════════════════════════════════════════════╗
║                 投資訊號（INVESTMENT SIGNAL）              ║
╠══════════════════════════════════════════════════════════╣
║  訊號:    看多 BULLISH │  評分:    8.5 / 10            ║
║  置信度:  高 HIGH      │  週期:    長期 LONG-TERM     ║
╠══════════════════════════════════════════════════════════╣
║  操作:    買入 BUY     │  信念:    強 STRONG           ║
╚══════════════════════════════════════════════════════════╝
```

每次分析強制包含三個部分：

1. **Data & Sources 頭部**——數據日期、來源、獲取方式、置信度
2. **JSON 尾部**——`{signal, score, confidence, ...}` 供下游自動化消費
3. **普通投資者解讀**——意味著什麼、關鍵驅動、最大風險、適合誰、下一步——**零行話**，技術術語出現時附術語表

---

## 🌍 三種執行方式

| 模式 | 適用場景 | 用法 |
|------|----------|------|
| **MCP 模式**（預設） | 帶本地工具的 Claude Code | 數據自動獲取、快取、截斷 |
| **純 Prompt 模式** | ChatGPT / Claude.ai / 任意 LLM | 使用 `prompts/stock-eval-prompt.md`——結構化框架，無需本地環境 |
| **獨立腳本** | CI、Notebook、其他 Agent | `python3 scripts/valuation.py --config x.json` |

## 🏭 產業 KPI 包

深度分析技能按產業切換指標（`docs/industries/`）：

| 包 | 產業特有指標 |
|----|-------------|
| `tech.md` | ARR、NRR、Rule of 40、Magic Number、LTV/CAC |
| `bank.md` | CET1、NIM、Efficiency Ratio、NPL、P/B 估值邏輯、AH 內銀提示 |

---

## 🔌 資料來源 —— 永遠免費

| 優先級 | 來源 | 覆蓋 | 認證 |
|--------|------|------|------|
| P0 | **yfinance** | 全球行情、基本面、歷史（美/港/中） | 無 |
| P0 | **HKEX News** | 港股披露易 | 無 |
| P1 | **SEC EDGAR** | 美股申報（10-K/10-Q/8-K） | 無 |
| P1 | **FRED** | 美國及全球宏觀序列 | 無 |
| P2 | **NewsAPI + RSS** | 新聞訊號（免費額度 + 訂閱源） | 免費 Key |
| P3 | 東方財富 / 新浪 | A 股備用（已文件化） | 無 |

> 零訂閱、零付費 API。唯一可選的 Key 是 NewsAPI 免費額度，其餘全部無需任何憑證。

## 🗂️ 倉庫結構

```
├── .mcp.json                     # 本地 MCP 伺服器註冊
├── .claude/                      # 命令 + mode/style 配置
├── community-skills/             # 24 個技能: probe(3) dive(5) track(3) landscape(3) + shared
│   └── _shared/signal-block.md   # 輸出標準（EN + 中文）
├── anthropic-equity-research-skills/  # 內建深度研究深度研究參考（懶加載）
├── mcp-server/                   # FastMCP 伺服器：SQLite 快取 + 各數據源客戶端
├── scripts/                      # ⭐ valuation.py · forensic.py（純標準庫）
├── prompts/                      # 面向非 Claude Code 用戶的純 LLM 模式
├── docs/
│   ├── data-sources.md           # EN · 中文简体 · 中文繁體
│   ├── tools.md                  # MCP 工具參考（EN · 中文 · 繁體）
│   └── industries/               # 產業 KPI 包
└── SKILL.md                      # 技能清單（供 Registry 使用）
```

## 🧠 Token 紀律

- 每個技能 ≤300 行，按需加載；內建深度研究參考僅在使用者明確選擇時懶加載
- 所有 MCP 輸出有上限：行情 ≤100 行 · 批量 ≤10 檔 · SQL ≤20 行
- 優先使用 `batch_ticker_info` 而非重複單檔呼叫；優先預聚合指標而非原始報表
- `--depth quick|balanced|deep` 按問題規模伸縮證據量

## 🤝 致謝

- 估值方法論改編自 [rollingSirius/equity-research-skill](https://github.com/rollingSirius/equity-research-skill)（MIT）——重寫為零依賴標準庫版本
- Signal Block 格式與論點證偽模式受 [yennanliu/InvestSkill](https://github.com/yennanliu/InvestSkill) 啟發
- 內建深度技能改編自 Anthropic 股票研究技能集

## 📄 授權條款

MIT —— 見 [LICENSE](LICENSE)。
