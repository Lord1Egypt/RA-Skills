<div align="center">

# 📈 CC Fintech Research Toolkits

**The Free Equity Research Agent — Institutional-Grade Analysis for US · HK · CN Markets, Zero Subscription**

[![GitHub Stars](https://img.shields.io/github/stars/fredtai/Fintech-research?style=social)](https://github.com/fredtai/Fintech-research/stargazers)
[![Version](https://img.shields.io/badge/version-2.2.0-blue.svg)](https://github.com/fredtai/Fintech-research/releases)
[![100% Free](https://img.shields.io/badge/cost-%240-brightgreen.svg)](#data-sources--free-forever)
[![Zero Dependency Core](https://img.shields.io/badge/dependencies-stdlib%20core-brightgreen.svg)](scripts/)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-native-blueviolet.svg)](#-quick-start)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](#-license)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

---

## ✨ What Is This?

**CC Fintech Research Toolkits** turns Claude Code into a professional equity research agent covering **global markets** — US equities (AAPL, NVDA, TSLA), Hong Kong equities (0700.HK, 9988.HK), and A-share Connect — through one unified interface.

> 🎯 **Data-first, valuation-ready, human-readable.** Real market data flows in automatically through a free local MCP server; institutional-grade valuation engines (DCF, Reverse DCF, EPV, EVA, Monte Carlo) and forensic accounting scanners (Beneish M-Score, Altman Z-Score) analyze it — and every conclusion arrives with a plain-language summary for non-professional readers.

### Why This Exists

Most equity research tools force a trade-off:

| Typical Tool | The Problem |
|--------------|-------------|
| Paid terminals (Bloomberg, FactSet) | Expensive, enterprise-only, steep learning curve |
| Pure-prompt skill packs | No real data — the AI either hallucinates numbers or asks you to paste them |
| Web dashboards | No workflow integration, no thesis tracking, no reproducibility |

This project removes the trade-off: **real data + institutional methods + zero cost**, all self-hosted.

---

## 🚀 Quick Start

### Install from GitHub

```bash
git clone https://github.com/fredtai/Fintech-research.git
cd Fintech-research
pip install -r requirements.txt
claude
```

Then inside Claude Code: run `/mcp` to confirm the local server connects, and start with `/probe AI us`.

### Install from ClawHub

```bash
clawhub install fredtai/fintech-research
# or
npx clawhub@latest install fredtai/fintech-research
```

### 30-Second Demo

```
You:    /dive 0700.HK

Claude: [fetches real data via local MCP → runs analysis → Signal Block]
        ╔══════════════════════════════════════════╗
        ║  Signal: BULLISH · Score 8.2/10 · HIGH   ║
        ╚══════════════════════════════════════════╝
        ## 普通投资者解读
        Simply put: you're paying 12x earnings for a company
        growing 15%/yr — like buying quality at half price...
```

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                        YOU (Claude Code)                          │
│     /probe      /dive      /track      /landscape      /value      │
└──────────────────────────────┬─────────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │   Command Dispatch    │  .claude/commands/*.md
                    │  + Skill Library      │  community-skills/ (24)
                    └──────────┬────────────┘
                               │
              ┌────────────────┼─────────────────────┐
              │                │                     │
     ┌────────▼───────┐ ┌──────▼────────┐  ┌─────────▼────────┐
     │  Local MCP       │ │  Valuation  │  │  Forensic        │
     │  Data Server     │ │  Engine     │  │  Scanner         │
     │  (free sources)  │ │  (stdlib)   │  │  (stdlib)        │
     └────────┬───────────┘ └─────────────┘  └──────────────────┘
              │
     ┌────────┴──────────────────────────────────────────┐
     │  yfinance │ SEC EDGAR │ HKEX │ FRED │ NewsAPI/RSS   │  100% free
     └───────────────────────────────────────────────────────┘
                               │
                    ┌───────────▼────────────┐
                    │  SQLite Cache (TTL)    │  1h price / 4h fundamentals
                    └────────────────────────┘
```

**Design principles:** thin MCP layer (fetch → cap rows → cache), heavy analysis in zero-dependency stdlib scripts, every output capped and pre-aggregated for token discipline.

---

## 📋 Command Reference

| Command | Purpose | Example |
|---------|---------|---------|
| `/probe` | Thematic discovery, screening, idea generation | `/probe AI us`, `/probe EV hk` |
| `/dive` | Deep fundamental analysis on a single ticker | `/dive AAPL`, `/dive 0700.HK` |
| `/track` | Portfolio monitoring, thesis check, watchlist | `/track NVDA`, `/track` (watchlist) |
| `/landscape` | Macro analysis across CN–HK–US | `/landscape global` |
| `/value` | Institutional-grade valuation engine | `/value dcf 0700.HK`, `/value reverse AAPL` |

Every command supports `--depth quick|balanced|deep` (token control) and works with **US tickers**, **`.HK` tickers**, and **AH pairs**.

---

## 🧮 Valuation Engine (`scripts/valuation.py`)

Zero-dependency Python (stdlib only). Run standalone or via `/value`:

| Method | What It Answers |
|--------|-----------------|
| **3-Scenario DCF** | Probability-weighted fair value (Bull 25% / Base 50% / Bear 25%) with fade and dilution |
| **Reverse DCF** ⭐ | *What growth rate is the current price already assuming?* — the single most useful institutional habit |
| **EPV** | Greenwald earnings-power value — if the company stopped growing today, what is it worth? (moat test) |
| **EVA** | Is ROIC > WACC? Does growth create or destroy value? |
| **Monte Carlo** | P10–P90 fair-value distribution when uncertainty is high |
| **PVGO** | How much of the price pays for growth vs. the existing business |
| **Kelly-lite** | Position-sizing reference from upside/downside asymmetry |

```bash
python3 scripts/valuation.py --demo   # full worked example with plain-language summary
```

## 🔍 Forensic Accounting (`scripts/forensic.py`)

Detect earnings manipulation and distress **before** you invest:

| Check | Detector |
|-------|----------|
| **Beneish M-Score** | 8-variable statistical model for profit manipulation (M > −1.78 = warning) |
| **Altman Z-Score** | 5-variable bankruptcy predictor (Z < 1.81 = distress zone) |
| **Earnings Quality** | CFO vs Net Income — real cash or accounting accruals? |
| **Red Flags** | Receivables outpacing sales, margin erosion, soft-asset inflation |

Output: an **A/B/C/D credibility grade** plus a plain-language explanation.

```bash
python3 scripts/forensic.py --demo-healthy        # → Grade A
python3 scripts/forensic.py --demo-manipulative   # → Grade D 🚨
```

---

## 📡 Standardized Output: Signal Block

All 24 skills share one output contract — machine-readable **and** human-readable:

```
╔══════════════════════════════════════════════════════════╗
║                 INVESTMENT SIGNAL                        ║
╠══════════════════════════════════════════════════════════╣
║  Signal:      BULLISH   │  Score:      8.5 / 10         ║
║  Confidence:  HIGH      │  Horizon:    LONG-TERM        ║
╠══════════════════════════════════════════════════════════╣
║  Action:      BUY       │  Conviction: STRONG           ║
╚══════════════════════════════════════════════════════════╝
```

Every analysis closes with **three mandatory parts**:

1. **Data & Sources header** — as-of date, source, retrieval mode, confidence
2. **JSON footer** — `{signal, score, confidence, ...}` for downstream automation
3. **普通投资者解读 (Plain-Language Summary)** — what it means, key drivers, biggest risk, who it suits, next steps — **zero jargon**, with a glossary when technical terms appear

---

## 🌍 Three Ways to Run

| Mode | When | How |
|------|------|-----|
| **MCP mode** (default) | Claude Code with local tools | Data auto-fetched, cached, capped |
| **Pure-prompt mode** | ChatGPT / Claude.ai / any LLM | Use `prompts/stock-eval-prompt.md` — structured framework, no local setup |
| **Standalone scripts** | CI, notebooks, other agents | `python3 scripts/valuation.py --config x.json` |

## 🏭 Sector KPI Packs

Deep-dive skills adapt metrics by industry (`docs/industries/`):

| Pack | Industry-Specific Metrics |
|------|---------------------------|
| `tech.md` | ARR, NRR, Rule of 40, Magic Number, LTV/CAC |
| `bank.md` | CET1, NIM, Efficiency Ratio, NPL, P/B logic, AH bank notes |

---

## 🔌 Data Sources — Free Forever

| Priority | Source | Coverage | Auth |
|----------|--------|----------|------|
| P0 | **yfinance** | Global quotes, fundamentals, history (US/HK/CN) | None |
| P0 | **HKEX News** | HK disclosures | None |
| P1 | **SEC EDGAR** | US filings (10-K/10-Q/8-K) | None |
| P1 | **FRED** | US & global macro series | None |
| P2 | **NewsAPI + RSS** | News signals (free tier + feeds) | Free key |
| P3 | East Money / Sina | CN A-share fallback (documented) | None |

> Zero subscriptions. Zero paid APIs. The only optional key is a free NewsAPI tier; everything else works with no credentials.

## 🗂️ Repository Structure

```
├── .mcp.json                     # Local MCP server registration
├── .claude/                      # Commands + mode/style config
├── community-skills/             # 24 skills: probe(3) dive(5) track(3) landscape(3) + shared
│   └── _shared/signal-block.md   # Output standard (EN + 中文)
├── anthropic-equity-research-skills/  # Vendored deep-dive references (lazy-loaded)
├── mcp-server/                   # FastMCP server: SQLite cache + source clients
├── scripts/                      # ⭐ valuation.py · forensic.py (stdlib only)
├── prompts/                      # Pure-LLM mode for non-Claude-Code users
├── docs/
│   ├── data-sources.md           # EN · 中文简体 · 中文繁體
│   ├── tools.md                  # MCP tool reference (EN · 中文 · 繁體)
│   └── industries/               # Sector KPI packs
└── SKILL.md                      # Skill manifest for registries
```

## 🧠 Token Discipline

- Skills ≤300 lines, loaded on demand; vendored deep-dive references lazy-loaded only on explicit selection
- All MCP outputs capped: price history ≤100 rows · batch ≤10 tickers · SQL ≤20 rows
- Prefer `batch_ticker_info` over repeated single calls; pre-aggregated ratios over raw statements
- `--depth quick|balanced|deep` scales evidence volume to the question

## 🤝 Credits

- Valuation methodology adapted from [rollingSirius/equity-research-skill](https://github.com/rollingSirius/equity-research-skill) (MIT) — rewritten as zero-dependency stdlib
- Signal Block format and thesis-invalidation patterns inspired by [yennanliu/InvestSkill](https://github.com/yennanliu/InvestSkill)
- Vendored deep-dive skills adapted from Anthropic's equity-research skill collection

## 📄 License

MIT — see [LICENSE](LICENSE).
