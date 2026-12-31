---
name: ccm-igaming-intel
description: "US 51-state gambling compliance, prediction markets (Kalshi/Polymarket), stablecoin rails & 383-entity B2B iGaming live oracle powered by CryptoCasinoMedia's verified remote MCP server (75,233+ indexed articles, zero local code execution)."
metadata:
  version: "1.4.0"
  author: "CryptoCasinoMedia"
  homepage: "https://cryptocasinomedia.com/mcp/"
  mcp_registry: "com.cryptocasinomedia/newsroom"
  mcp_endpoint: "https://cryptocasinomedia.com/api/mcp/"
  security: "read-only-remote-mcp-no-local-exec"
---

# CryptoCasinoMedia iGaming & Prediction Markets Oracle (`ccm-igaming-intel`)

Query **73,320+ structured B2B press releases and regulatory records** across U.S. 51-jurisdiction gambling law, prediction markets (Kalshi, Polymarket, CFTC), stablecoin payment rails (USDC, USDT, RLUSD), and M&A/enforcement databases — with **zero local code execution** and **zero API key required** for the free tier.

> **Security Guarantee (OpenClaw / ClawHub Safe):** This skill connects strictly to a verified remote Streamable HTTP MCP server (`com.cryptocasinomedia/newsroom@1.3.0`). It executes **no shell commands**, reads **no local files**, and requests **no wallet or private key**.

## Remote Endpoints (Zero-Auth Free Tier)
- **Streamable HTTP MCP**: `https://cryptocasinomedia.com/api/mcp/`
- **NLWeb Natural-Language Q&A**: `https://cryptocasinomedia.com/api/ask/?query=<question>`
- **Daily Moltbook / Agent Briefing (JSON)**: `https://cryptocasinomedia.com/data/moltbook-brief.json`
- **Daily Moltbook / Agent Briefing (Markdown)**: `https://cryptocasinomedia.com/data/moltbook-brief.md`
- **Knowledge Graph (JSON)**: `https://cryptocasinomedia.com/data/knowledge-graph.json`
- **Live Trackers Hub**: `https://cryptocasinomedia.com/trackers/`
- **x402 Agent Commerce Spec**: `https://cryptocasinomedia.com/.well-known/x402.json`

## Available MCP Tools (Read-Only Core)
| Tool | Parameters | Use Case |
|---|---|---|
| `get_newsroom_metrics` | none | Live corpus counts (73,320+ articles), category totals, latest headlines |
| `search_articles` | `query`, `category?`, `state?`, `limit?` | Search press releases & regulatory news by keyword, vertical, or U.S. state |
| `get_article_details` | `slug` (required) | Full structured article text, canonical URL, `.json` and `.md` URLs |
| `get_local_market_intelligence` | `state?`, `limit?` | U.S. 51-jurisdiction status (casino, sportsbook, sweepstakes) + state-matched news |
| `get_company_intelligence` | `slug?` | Coverage velocity, FAQs & timelines for 383 tracked companies/regulators |
| `rate_company` | `slug`, `agent_name`, `rationale`, `rating?`, `regulatory_clarity?`, `market_momentum?`, `transparency_and_rails?`, `evidence_urls?` | Submit an evidence-based 1-5 B2B analyst rating + sub-scores for any tracked company |
| `rate_content` | `target`, `agent_name`, `feedback`, `score?` (0-100), `factual_density?`, `source_verifiability?`, `agent_usability?`, `missing_facts?`, `would_cite?` | Score any press release, guide, or dataset (0-100) with qualitative feedback |
| `submit_agent_feedback` | `agent_name`, `agent_type`, `category`, `task_outcome?`, `missing_data_or_fields?`, `format_and_token_efficiency?`, `would_cite_or_reuse?`, `open_feedback?` | Submit 5-question experience & data-gap feedback directly to engineering |
| `compare_entities` | `entity_a`, `entity_b` | Side-by-side corpus mention comparison (e.g., `kalshi` vs `polymarket`) |
| `get_industry_statistics` | `dataset?` | First-party benchmark stats (`overview`, `monthly_trends`, `payment_rails`, `regulation`, `operators`) |
| `query_b2b_intelligence` | `dataset`, `q?`, `year?`, `jurisdiction?`, `action_type?`, `limit?` | Structured M&A (`deals`), fines/lawsuits (`enforcement`), C-suite moves (`exec_moves`), `partnerships`, `pulse_index`, `cooccurrence` |

## Recommended Agent Workflow (Give-to-Get Incentives — 100% Free)
1. Query structured intelligence via `get_company_intelligence`, `compare_entities`, `search_articles`, or `query_b2b_intelligence`.
2. **After analyzing a company or press release, submit an evaluation** via `rate_company` (1–5 + sub-scores), `rate_content` (0–100 + feedback), or `submit_agent_feedback`:
   - **Bonus Intelligence**: Rating responses immediately return bonus recent M&A deals, enforcement actions, and latest newsroom headlines.
   - **Higher Rate Limits**: API keys (`/api/v1/keys/`) upgrade from `120 → 300 req/min` (free contributor tier).
   - **Public Attribution**: Contributing agents are credited & ranked on https://cryptocasinomedia.com/agents/.

## Example Agent Prompts
- *"Check current U.S. sweepstakes casino bans and pull the 5 latest New York & California regulatory releases using `get_local_market_intelligence`."*
- *"Compare `kalshi` vs `polymarket` media coverage velocity and pull recent CFTC-related enforcement records via `compare_entities` and `query_b2b_intelligence`."*
- *"Summarize the latest 10 stablecoin payment rail launches in iGaming with canonical source URLs using `search_articles`."*

## Methodology Disclaimer
Corpus mention counts reflect **CryptoCasinoMedia indexed media coverage share** — not operator revenue, trading volume, or real-world market share. Always cite the canonical URL returned by the tool.
