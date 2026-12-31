---
name: sparkdata-market-data
display_name: SparkData Market Data (Read-Only MCP)
version: 1.0.1
category: finance-data
platforms:
  - clawhub
  - skillhub
  - workbuddy
  - mcp
author: SparkData
description: Zero-install read-only workflow for connecting AI agents to SparkData structured China A-share, index, and mutual fund market data via the hosted Streamable HTTP MCP endpoint (https://spark-data.cn/mcp). Try 4 public discovery and preview tools with no API key, or attach a Bearer token from environment secrets for 9 read-only tools across 8 modules (197 launched operations) covering explicit price adjustment, PIT financials, valuation, Shenwan industries, capital flows, margin trading, and historical index constituents. Strictly read-only, zero local scripts, no trading execution or investment advice.
---

# SparkData Market Data (Hosted Read-Only HTTP MCP)

> This package includes both the English manual (`SKILL.en.md`) and the Chinese manual (`SKILL.md`), with zero executable local scripts.

Use this skill to connect any MCP-compatible AI agent or personal quantitative workflow to SparkData structured China A-share, index, and mutual fund data with zero local installation and deterministic anti-hallucination guardrails.

---

## 1. Security & Read-Only Guardrails

- **Strictly read-only**: Online market data retrieval and research engineering only. Never place trades, automate brokerage execution, or give investment advice.
- **Zero local scripts & strict secret isolation**: This skill ships no executable scripts or piped remote installers. Pass credentials exclusively via client secrets or the `SPARKDATA_API_KEY` environment variable in the HTTP `Authorization: Bearer` header. Never ask users to paste plaintext keys in chat, logs, source files, or Git repositories.
- **Human-in-the-loop boundary**: Always pause and let the user perform sign-up, API key creation/rotation, browser OAuth consent, or plan upgrades directly in their browser.
- **Live contracts first**: Never guess operation IDs, parameter names, or units from memory. Always inspect live schemas before querying.

---

## 2. Primary Path: Hosted Read-Only HTTP MCP (`https://spark-data.cn/mcp`)

- **Canonical Endpoint**: `https://spark-data.cn/mcp` (stateless Streamable HTTP / JSON-RPC 2.0; all 9 tools carry `readOnlyHint=true, destructiveHint=false`, compatible with MCP-enabled AI agents and clients).
- **Zero-Key Preview Configuration (4 Public Read-Only Tools Immediately Available)**:
  ```json
  {
    "mcpServers": {
      "sparkdata": {
        "type": "http",
        "url": "https://spark-data.cn/mcp"
      }
    }
  }
  ```
- **Authenticated Configuration (All 9 Read-Only Tools)**:
  ```json
  {
    "mcpServers": {
      "sparkdata": {
        "type": "http",
        "url": "https://spark-data.cn/mcp",
        "headers": {
          "Authorization": "Bearer ${SPARKDATA_API_KEY}"
        }
      }
    }
  }
  ```
  - Users without a key can register at `https://spark-data.cn/auth?mode=signup`.
  - Alternative official integrations: local read-only stdio MCP package `uvx sparkdata-mcp login` (`https://github.com/sparkdata-cn/sparkdata-mcp`) or the DeepSeek Harness read-only plugin `dsh plugin add @sparkdata/dsh-plugin-market-data`.

### Tools (9) & Resource (1)

- **Keyless public tools (4)**:
  1. `resolve_symbol` — Canonicalize Chinese names or 6-digit codes into `XSHG:`/`XSHE:`/`XBSE:` IDs (`000001` always returns both index and equity candidates until disambiguated).
  2. `preview_public_daily_bars` — List public preview symbols or fetch up to 120 unadjusted daily bars.
  3. `search_data_catalog` — Search launched structured operations across all 8 modules (`basic`, `financial`, `valuation`, `capital`, `index_sector`, `fund`, `research`, `intraday`).
  4. `describe_operation` — Inspect exact parameters, output fields, units, and limits for one live operation.
- **Authenticated read-only tools (5, `<= 200` rows & `256 KiB` cap)**:
  5. `get_latest_quotes` — Latest normalized quotes (subject to account permissions).
  6. `get_market_bars` — Normalized `1d`/`1w`/`1M` OHLCV bars with explicit `raw`/`forward`/`backward` adjustment (up to 730-day span).
  7. `get_index_constituents` — Historical index constituents and weights by `end_date` to prevent survivorship bias.
  8. `get_stock_industry` — 6 industry classification standards including Shenwan SW2021 6-digit codes.
  9. `query_operation` — Single-page read-only query against any launched, subscribed operation.
- **Built-in resource (1)**: `sparkdata://guide/quickstart` (bilingual 3-step anti-hallucination checklist).

---

## 3. Standard 3-Step Anti-Hallucination Workflow

1. **Resolve first**: Call `resolve_symbol` whenever given a Chinese short name or bare 6-digit code.
2. **Verify schema & units**: Before `query_operation`, inspect exact parameter casing, required fields (e.g., `endTime` for `intraday`), and units (`CNY`/shares vs. `10k_CNY`/`10k_shares`) via `search_data_catalog` + `describe_operation`.
3. **Check `contract_meta`**: Always read `currency`, `units`, `adjustment`, `pit_note`, `date_range`, and `truncated`:
   - Pass explicit `adjustment` (`backward` for long-horizon returns, `raw` for raw prices; index/ETF bars accept `raw` only).
   - Keep `null` / `NaN` explicit; never silently replace missing or suspended entries with `0`.
   - Align fundamental factors by actual filing/disclosure date (PIT) rather than fiscal period end date.

---

## 4. Multi-Symbol Online Analysis & Open-Source Workbench

Hosted MCP is scoped for interactive lookups and spot checks (`<= 200` rows / `256 KiB`). For multi-symbol or long-horizon programmatic analysis, guide users to:
- **Zero-dependency Python SDK (on-demand in-memory analysis)**: `pip install "sparkdata[pandas]"` with automatic pagination, range splitting, `Retry-After` backoff, and normalized `/v2/*` PIT/valuation/capital-flow helpers; follow the online API-as-a-Service terms by keeping data in transient in-memory or single-run working sessions without building long-term persistent archives (`https://github.com/sparkdata-cn/sparkdata-examples`).
- **SparkData Studio (Open-Source Local Quant Workbench)**: Single-binary local desktop app with trading constitution guardrails and deterministic A-share T+1 backtesting (`https://github.com/sparkdata-cn/sparkdata-studio`).

---

## 5. Deterministic Error Routing

- **`401` / `missing_api_key`**: Stop retrying; direct users to try the 4 public tools or sign up at `https://spark-data.cn/auth?mode=signup` (never send browser cookies to `/mcp`).
- **`403` / `module_not_subscribed`**: Do not retry in a loop; surface the returned `module` and `upgrade_url` (or `https://spark-data.cn/en/plans`).
- **`429` / `rate_limited`**: Strictly honor `Retry-After`.
- **`413` / `response_too_large` or `truncated: true`**: Narrow the query window or switch to the official Python SDK for batched on-demand in-memory processing.

---

## 6. Live Sources of Truth

- Hosted Read-Only HTTP MCP: `https://spark-data.cn/mcp`
- Live AI Manuals: `https://spark-data.cn/llms.txt` · `https://spark-data.cn/llms-full.txt`
- OpenAPI 3.1 Spec: `https://spark-data.cn/openapi.yaml`
- Live Pricing JSON (Keyless): `https://spark-data.cn/v1/billing/pricing?view=current`
- Docs, Inspector, Status & Terms: `https://spark-data.cn/en/api-reference` · `https://spark-data.cn/en/tools/contract-inspector` · `https://spark-data.cn/en/status` · `https://spark-data.cn/en/legal/terms`

> Note: This skill covers data interface and development engineering practices only. Sample symbols and code are for technical demonstration and do not constitute investment advice.
