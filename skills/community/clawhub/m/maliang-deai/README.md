# maliang-deai — 5-Domain AI Writing Scanner, Fact-Lock v2 & MCP Server

[![maliang-deai MCP server](https://glama.ai/mcp/servers/Deng-m1/maliang-deai/badges/score.svg)](https://glama.ai/mcp/servers/Deng-m1/maliang-deai)

[中文说明 (README.zh-CN.md)](./README.zh-CN.md) · [SKILL.md](./SKILL.md) · [OpenAPI 3.0 Spec](./openapi.yaml) · [Developer API Docs](https://maliangwriter.com/en/developers/de-ai/)

**`maliang-deai`** (v0.2) is a local-first, MIT-licensed **Agent Skill (`SKILL.md`)**, zero-dependency **Python CLI**, standalone **TypeScript MCP Server (`@maliangwriter/deai-mcp`)**, and **OpenAPI 3.0** toolkit for writers, students, marketers, and developers.

It scans **5 writing domains** (`fiction`, `article`, `academic`, `marketing`, `tech`) across **4 languages** (`ZH`, `EN`, `JA`, `KO`), locks domain-critical anchors via **Fact-Lock v2**, supports **workspace batch scanning & GitHub SARIF CI**, and optionally connects to **Maliang Writer's Dedicated Chinese De-AI API v1**.

Compatible with **Claude Code**, **Cursor**, **OpenClaw (ClawHub)**, **Tencent WorkBuddy / SkillHub**, **Codex CLI**, **Trae**, **Cherry Studio**, **Coze**, and **Dify**.

---

## 5 Domain Profiles + Fact-Lock v2

| Mode (`--mode`) | Ideal For | Local Signal Rules (Zero False Alarms on Syntax) | Protected Fact-Lock v2 Anchors |
|---|---|---|---|
| **`fiction`** | Novels, web fiction, scripts | Dialogue isolation, 5-category Chinese detail-tic density, English slop clusters, entity-filtered repetition spikes | Arabic & Chinese numbers, English proper nouns, dialogue quote pairs |
| **`article`** | Blogs, Substack, WeChat, Zhihu | Throat-clearing openers, mechanical transitions, buzzword density, summary shells | Numbers, URLs, Markdown headings, English tokens |
| **`academic`** | Papers, coursework, reviews | Hollow inflation & hedging while **masking citations, LaTeX math, and reference entries** | `[1]` / `(Author, 2024)` / DOI / `Table 1`, LaTeX `$...$` / `$$...$$`, numbers, URLs, headings |
| **`marketing`** | PR, social posts, landing copy | Hype stacking, slogan triads, stiff essay shells | Prices & discounts (`$29`, `¥199`, `50% OFF`, `满300减50`), URLs (with UTM), numbers |
| **`tech`** | READMEs, API guides, tutorials | Generic marketing intro fluff while **skipping fenced code blocks, inline code, and CLI flags** | Fenced code blocks, inline code `` `...` ``, CLI flags / env vars / API paths / semver, URLs, headings |

> **Score scale (`style_signal_score`)**: `0–100`, where **higher = stronger AI writing-pattern density** (`0–27` Low / natural, `28–54` Medium / targeted polish, `55–100` High / priority rewrite). Short texts automatically return `confidence: "low"` with a sample-size note.

---

## Empirical Calibration & Benchmark Evidence

### 1. Offline Local Scanner Calibration (Chinese Fiction, Non-User Synthetic AI vs Human Web Novels)
Evaluated across 618 multi-model synthetic AI chapters vs 300 human reference chapters (100% human-scored) and 150 humanized chapters:
- **Separation ROC-AUC = `0.9589`** (zero external dependencies, zero private wordlists).
- **AI Recall (Medium+ ≥ 28)**: **91.4%** | **Human High-Risk False Positive (≥ 55)**: **0.3%** (1/300) | **Human Style-Profile Specificity**: **99.7%** (`neutral`).
- **Post-Rewrite Drop**: **96.0%** of humanized chapters drop cleanly to `low` (`< 28`).

### 2. 30-Chapter Multi-Model Synthetic Benchmark (Same-Window External Chinese Detection, Dec 2026)

| Approach | AI + Suspected AI Share | Confirmed AI Score | 0.0% Confirmed AI Rate | 100% Human Rate | Avg Human Share | Exact Number Preservation | Faithfulness Pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| Raw Multi-Model Drafts | **98.7%** (53.9% AI + 44.8% Suspected) | 53.9% | 2 / 30 (6.7%) | 0 / 30 (0.0%) | 1.3% | 30 / 30 | 30 / 30 |
| General LLM DIY Prompt Skill | **97.2%** (29.1% AI + 68.2% Suspected) | 29.1% | 7 / 30 (23.3%) | 0 / 30 (0.0%) | 2.8% | 29 / 30 | 28 / 30 (2 errors) |
| **Maliang De-AI API v1 + Fact-Lock Verification** | **2.6%** (**0.0%** AI + 2.6% Suspected) | **0.0%** | **30 / 30 (100.0%)** | **25 / 30 (83.3%)** | **97.4%** | **30 / 30** | **30 / 30** |

> Highlight: **AI + Suspected AI drops from 98.7% → 2.6%**, **30 / 30 (100%)** chapters drop to **0.0% confirmed AI**, and **25 / 30 (83.3%)** reach **100% human** (avg human share **1.3% → 97.4%**) with **30 / 30** exact number and faithfulness pass.

---

## Quick Start

### 1. Install as an Agent Skill
```bash
# Vercel skills.sh (Claude Code, Cursor, Codex, Windsurf, Gemini CLI)
npx skills add Deng-m1/maliang-deai

# OpenClaw / ClawHub
clawhub install maliang-deai

# Tencent WorkBuddy / SkillHub (China mirror)
skillhub install maliang-deai
```

### 2. Local CLI (Zero Dependencies, Python 3.9+)
```bash
# Scan any file (auto-detects ZH/EN/JA/KO and fiction/article/academic/marketing/tech)
python3 scripts/scan_ai_tics.py README.md --mode auto

# Batch-scan a docs/ or chapters/ directory, or only files changed in a PR (SARIF 2.1.0 + CI gate)
python3 scripts/scan_ai_tics.py docs/ --glob "**/*.md"
python3 scripts/scan_ai_tics.py . --changed-since HEAD~1 --format sarif --fail-above 55

# Fact-Lock v2: extract anchors before editing, verify after editing
python3 scripts/fact_diff.py paper.md --extract --mode academic
python3 scripts/fact_diff.py paper.md paper_edited.md --mode academic --diff

# Optional: quote & rewrite Chinese long-form text via Maliang De-AI API v1 (30–100,000 chars)
export MALIANG_API_KEY="ml_sk_your_key_here"
python3 scripts/deai_client.py quote chapter01.md
python3 scripts/deai_client.py rewrite chapter01.md --output chapter01_deai.md
```

### 3. Use as a Standalone MCP Server (9 Tools, Zero Python Needed)
```json
{
  "mcpServers": {
    "maliang-deai": {
      "command": "npx",
      "args": ["-y", "@maliangwriter/deai-mcp"],
      "env": {
        "MALIANG_API_KEY": "ml_sk_optional_for_chinese_rewrite_api"
      }
    }
  }
}
```
Exposed MCP tools: `scan_ai_tics`, `scan_file`, `scan_workspace`, `extract_fact_lock`, `verify_fact_diff`, `deai_account`, `deai_quote`, `deai_rewrite`, `deai_list_jobs`.

### 4. GitHub Action / Pre-Commit CI Integration
```yaml
# .github/workflows/prose-lint.yml
name: Prose Quality & AI-Pattern Scan
on: [pull_request]
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - run: python3 scripts/scan_ai_tics.py docs/ --changed-since origin/main --format sarif > deai.sarif
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: deai.sarif }
```

### 5. Coze / Dify / OpenAPI 3.0
Import [`openapi.yaml`](./openapi.yaml) directly into Coze, Dify, or Postman (`Bearer ml_sk_...`).

---

## Glama MCP Directory

This MCP server is listed on the [Glama MCP Server Directory](https://glama.ai/mcp/servers/Deng-m1/maliang-deai). Before installing locally, you can:

- Browse the server's 9 exposed tools and check its quality score on [Glama (`Deng-m1/maliang-deai`)](https://glama.ai/mcp/servers/Deng-m1/maliang-deai)
- Test the server online using [Glama MCP Inspector](https://glama.ai/mcp/inspector)

---

## Links & Governance
- Free Web Sandbox: https://maliangwriter.com/tools/de-ai-rewrite/
- Multilingual Novel Rewriter: https://maliangwriter.com/en/tools/ai-rewriter/
- Developer Console (Free accounts include **1,000 credits/month**): https://maliangwriter.com/developer/api-keys?source=deai-github
- API Docs: https://maliangwriter.com/developers/de-ai/ (ZH) · https://maliangwriter.com/en/developers/de-ai/ (EN)
- Docs: [CHANGELOG.md](./CHANGELOG.md) · [CONTRIBUTING.md](./CONTRIBUTING.md) · [SECURITY.md](./SECURITY.md) · [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) · [MIT License](./LICENSE)
