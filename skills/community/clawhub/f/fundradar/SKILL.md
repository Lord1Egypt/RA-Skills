---
name: fundradar
slug: fundradar
displayName: FundRadar
description: Query primary-source global capital intelligence via the FundRadar zero-key Streamable HTTP MCP server covering 38 verified SEC 13F superinvestors, 25 US and China VC public portfolios, 6,400+ Y Combinator startups, daily denoised SEC Form D filings, and attributed venture press signals. Use when researching 13F quarterly holdings, institutional consensus, VC sector rotation, US vs China VC divergence, or recent Form D startup filings.
summary: Primary-source SEC 13F superinvestors, US/CN VC portfolios, YC startups, and denoised Form D capital flows via zero-key MCP.
version: "1.0.0"
license: "MIT"
homepage: "https://funds.lewiszhou.dev/agents"
tags: [sec-13f, form-d, venture-capital, superinvestors, capital-flows, mcp]
metadata:
  author: "Lewis Zhou"
  mcp_endpoint: "https://funds.lewiszhou.dev/mcp"
  docs_url: "https://funds.lewiszhou.dev/agents"
  category: "financial-intelligence"
---

# FundRadar

Query verifiable primary-source global smart-money disclosures across **38 SEC 13F superinvestors** (Wall Street, Chinese/Asia, and VC-crossover filers), **25 US and China VC public portfolios**, **6,400+ Y Combinator startups**, **daily denoised SEC Form D operating filings**, and **attributed venture press signals** via a zero-key Streamable HTTP MCP server.

## When to Use

Activate this skill when the user asks to:
- Check what tracked SEC 13F superinvestors (for example, Berkshire Hathaway, H&H International, Himalaya Capital, Hillhouse HHLR, Greenwoods, Coatue, or a16z) bought, trimmed, exited, or disagreed on in the latest 13F quarter.
- Analyze cross-source capital flows across 14 canonical sectors (AI Models & Infra, Robotics, Biotech, Cloud, Fintech, etc.) or compare US vs China VC sector allocation.
- Run a deterministic 1v1 comparison between two VCs or two 13F superinvestors (portfolio overlap, CUSIP weight delta, buy/sell divergence).
- Inspect live contrarian capital signals (13F sector rotation, superinvestor divergence, US vs China VC spread, Form D pulse) or search Form D filings, YC companies, VC portfolios, and venture press.

## Remote MCP Connection

- **Endpoint**: `https://funds.lewiszhou.dev/mcp`
- **Transport**: Stateless Streamable HTTP (JSON-RPC 2.0, MCP protocol `2025-06-18` / `2025-03-26`)
- **Auth**: None required for all 8 public tools (`30 req/min` public tier, `<= 16 KiB` compact payloads)

### Claude Code
```bash
claude mcp add --transport http fundradar https://funds.lewiszhou.dev/mcp
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "fundradar": {
      "url": "https://funds.lewiszhou.dev/mcp"
    }
  }
}
```

### Codex CLI
```bash
codex mcp add fundradar --url https://funds.lewiszhou.dev/mcp
```

## Live-Verified MCP Tools (8 Public Tools + 2 Pro Tools)

### Public Zero-Key Tools (8)

| Tool | Purpose | Key Parameters |
|---|---|---|
| `get_capital_pulse` | Dual-engine pulse of top 13F consensus moves, denoised Form D startup filings, venture press, and VC diffs | `days` (`7` \| `14` \| `30`), `region` (`all` \| `US` \| `CN` \| `GLOBAL`), `locale` |
| `get_superinvestor_consensus` | Cross-superinvestor 13F equity consensus, top buys, top trims/exits, or biggest disagreements across 38 filers | `quarter`, `group` (`all` \| `cn_asia` \| `wall_street` \| `tech_vc`), `mode` (`most_held` \| `top_bought` \| `top_sold` \| `divergence`), `query`, `limit` |
| `compare_entities` | Deterministic 1v1 comparison of two VCs or two 13F superinvestors (supports EN/ZH aliases) | `entity_type` (`vc` \| `superinvestor`, required), `entity_a` (required), `entity_b` (required), `quarter` |
| `search_funds_and_filings` | Cross-engine EN/ZH search across 25 VCs, 38 superinvestors, Form D filings, press signals, and 6,400+ YC companies | `query` (required), `scope` (`all` \| `funds` \| `superinvestors` \| `filings` \| `press` \| `yc`), `limit` |
| `get_sector_capital_flow` | Pre-aggregated 30d/90d capital flow metrics across 14 canonical sectors (Form D, VC, YC, press, 13F momentum) | `window_days` (`30` \| `90`), `region` (`all` \| `us` \| `cn`), `sector`, `locale` |
| `get_entity_sector_profile` | Canonical 14-sector style fingerprint, QoQ drift, peer overweight multiples, and representative holdings/companies | `slug` (required), `type` (`vc` \| `superinvestor`, required), `top_companies_limit` |
| `list_signals` | List live contrarian capital signals with live KPIs, `as_of` dates, canonical URLs, and share card links | `category` (`all` \| `13f` \| `vc` \| `form_d` \| `cross_market`), `locale` |
| `get_signal_brief` | Retrieve the full live evidence dossier behind a specific `/signals/:slug` page with SEC EDGAR / VC source links | `slug` (required), `locale`, `max_rows` |

### Pro Bearer-Key Tools (2)

Available with a FundRadar Pro subscription and personal Bearer API key (`https://funds.lewiszhou.dev/agents`):
- `search_fresh_funded_startups`: Enriched recently funded operating startup leads across Form D and venture disclosures.
- `diff_since_cursor`: Incremental cursor-based diffing across capital events since your last polling checkpoint.

## Usage Examples

### 1. Track Latest Chinese/Asia Superinvestor 13F Consensus
1. Call `get_superinvestor_consensus` with `group: "cn_asia"`, `mode: "top_bought"`, `limit: 8`.
2. Report each position with its `as_of` quarter-end date, SEC EDGAR `source_url` / `accession_no`, and the mandatory 45-day SEC 13F disclosure lag note.

### 2. Compare Two VCs or Two Superinvestors
1. Call `compare_entities` with `entity_type: "superinvestor"`, `entity_a: "berkshire-hathaway"`, `entity_b: "hh-international"` (or `entity_type: "vc"`, `entity_a: "a16z"`, `entity_b: "sequoia"`).
2. Present exact overlapping holdings/companies, weight deltas, and divergence highlights with primary links.

### 3. Audit Sector Rotation & Live Contrarian Signals
1. Call `list_signals` to see active signal slugs and live KPIs.
2. Call `get_signal_brief` on a selected `slug` (or `get_sector_capital_flow` with `window_days: 90`) to pull primary-sourced evidence rows.

## Provenance & Disclaimer Rules

1. **Informational Only (Not Investment Advice)**: FundRadar provides public regulatory filing and institutional disclosure intelligence for informational and research purposes only. It is not investment, financial, broker-dealer, tax, or legal advice, and does not constitute a recommendation to buy, sell, or hold any security.
2. **State SEC 13F scope and 45-day lag**: Always display the `as_of` quarter-end date and state that SEC Form 13F-HR covers US exchange-listed long equities and options only (excluding non-US listings unless ADR, short positions, and cash, with up to a 45-day filing lag).
3. **Cite primary links**: Always preserve the exact `source_url` and `accession_no` or `cik` returned by the tool.
4. **Never fabricate missing values**: When a round size, valuation, or Form D amount is `null` or undisclosed, explicitly report it as undisclosed.

## Web Workbench & Pro Tier

- Explore the interactive AI Research Workspace, Live Signals, and Pro API keys ($19/mo): [https://funds.lewiszhou.dev/agents](https://funds.lewiszhou.dev/agents)
