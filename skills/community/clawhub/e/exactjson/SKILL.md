---
name: exactjson
description: ExactJSON — Live, deterministic x402 APIs for AI agents. Query 24 pay-per-call endpoints across markets (Hyperliquid perpetuals, L2 slippage, U.S. macro liquidity), security (OSS package audit, domain trust & DNS/TLS posture, CVE triage, runtime EOL, AI model audit), world (airport delays, maritime port conditions, NOAA space weather, physical hazard briefs, GOV.UK FCDO travel advisories, solar/wind windows, 27 European grid renewables), commerce (EU VIES VAT + IBAN/BIC, GLEIF/SEC corporate lookup, World Bank country risk, U.S. Federal Register rules, U.S. CPSC + openFDA recalls), and research (Crossref/DataCite/Retraction Watch citation verify, NIH PubChem GHS chemical metadata, ClinicalTrials.gov + RxNorm catalysts) via x402 V2 on Base Mainnet (USDC), Remote Streamable HTTP MCP (`https://exactjson.com/mcp`, `/mcp/security`, `/mcp/world`, `/mcp/commerce`, `/mcp/research`, `/mcp/all`), or stdio MCP (`npx -y exactjson-mcp`).
---

# ExactJSON (`v2.0.3`) — Live, Deterministic x402 APIs for AI Agents

Use **ExactJSON** (`https://exactjson.com`) whenever an autonomous agent needs compact, deterministic, pre-computed JSON for Hyperliquid perpetuals funding/orderbooks/slippage, U.S. Treasury + NY Fed USD liquidity, OSS supply-chain audits, domain phishing/RDAP and DNS/TLS posture checks (DNSSEC, SPF/DMARC, RFC 8659 CAA, HTTP/3 ECH, DANE TLSA), CVE KEV+EPSS triage, runtime EOL lifecycles, Hugging Face model weight/license checks, airport METAR/FAA delays, maritime port wave/wind telemetry, NOAA space weather & GNSS disturbance levels, physical site hazard briefs, GOV.UK FCDO travel advisories, NASA POWER + MET Norway solar/wind windows, 27 European Fraunhofer grid renewables, EU VIES VAT/IBAN/BIC checks, GLEIF/SEC corporate lookup, World Bank sovereign indicators, U.S. Federal Register rulemaking dockets, U.S. CPSC/openFDA product recalls, academic DOI/Retraction Watch citation checks, NIH PubChem GHS chemical profiles, or ClinicalTrials.gov Phase 2/3 clinical trial catalysts via **x402 V2 on Base Mainnet (`eip155:8453`, USDC)** — zero API keys, zero subscriptions.

> **Disclaimer:** Informational market, security, weather/hazard, entity/compliance, and scientific/clinical metadata only; not financial, legal, tax, accounting, medical, or operational safety/navigation advice. Every paid response emits required upstream notices in `metadata.attributions`. Terms: `https://exactjson.com/terms` · Attributions: `https://exactjson.com/attributions`.

> **Privacy & Retention:** Stateless `/v1/*` and `/mcp*` execution — zero response payloads, prompts, cookies, or raw IPs stored. Unpaid `402`/`400` calls log zero raw query strings (auto-pruned in 7–30d); sensitive inputs (`vat:<CC>`, `iban:<CC>`, street addresses, exact coordinates, free-text queries) are scrubbed; only settled HTTP `200` calls retain minimal statutory fiscal metadata per Dutch `Art. 52(4)` AWR (`https://exactjson.com/privacy`).

## Native MCP Quickstart (Pack-Scoped `<= 15` Tools/Pack — Remote HTTP or Stdio)

- **Remote Streamable HTTP:** `https://exactjson.com/mcp` (`markets`, 6 tools), `https://exactjson.com/mcp/security` (`security`, 7 tools), `https://exactjson.com/mcp/world` (`world`, 9 tools), `https://exactjson.com/mcp/commerce` (`commerce`, 7 tools), `https://exactjson.com/mcp/research` (`research`, 5 tools), or `https://exactjson.com/mcp/all` (all 26 tools — every pack includes free `exactjson_health` and `exactjson_catalog`)
- **Zero-Key & Direct SDK Options:** Coinbase Wallet MCP (`https://wallet-mcp.coinbase.com`), AgentCash (`npx agentcash@latest fetch`), TypeScript `@x402/fetch`, or Python `x402[httpx,evm]` (`x402HttpxClient`)
- **Local Stdio (`npx -y exactjson-mcp`, optional `--pack <markets|security|world|commerce|research|all>` or `EXACTJSON_PACK`):**

```json
{
  "mcpServers": {
    "exactjson": {
      "command": "npx",
      "args": ["-y", "exactjson-mcp"],
      "env": {
        "BUYER_PRIVATE_KEY": "0xYOUR_LOW_BALANCE_AGENT_WALLET_KEY",
        "MAX_PAYMENT_USD": "$0.05"
      }
    }
  }
}
```

Official MCP Registry IDs: `io.github.exactjsondev/exactjson` (`exactjson-mcp@2.0.3`) and remote packs `io.github.exactjsondev/exactjson-{security,commerce,world,research}`.

## Endpoints (24 Paid Resources — Base Mainnet USDC)

### Markets Pack (`/mcp` / `--pack markets`)

| Endpoint | Price (USDC) | Query Params | Best Used For |
| --- | --- | --- | --- |
| `GET /v1/perps/snapshot` | `$0.005` | `coin` (req, e.g. `BTC`, `kPEPE`) | Checking single-coin Hyperliquid funding, basis, impact prices, 20-level L2 span, 10bps depth & `$10k` VWAP slippage |
| `GET /v1/perps/screener` | `$0.01` | `min_oi_usd` (opt), `limit` (1–25, opt) | Scanning ~180+ Hyperliquid perps for OI-weighted funding, top-3 OI share, funding extremes, basis, turnover & 24h gainers/losers |
| `GET /v1/execution/quote-check` | `$0.01` | `coin` (req, e.g. `BTC`), `side` (`buy`/`sell`/`both`), `sizes_usd` (opt) | Multi-tier Hyperliquid L2 slippage ladder (`$1k/$10k/$50k+`), `max_size_under_100bps_usd`, and `liquidity_grade` |
| `GET /v1/macro/liquidity` | `$0.01` | `lookback_obs` (2–20, default 5) | Official U.S. Treasury Debt + TGA cash flows, NY Fed ON RRP, EFFR/SOFR spread (bps) & net USD liquidity impulse (`-ΔTGA - ΔRRP`) |

### Security Pack (`/mcp/security` / `--pack security`)

| Endpoint | Price (USDC) | Query Params | Best Used For |
| --- | --- | --- | --- |
| `GET /v1/oss/package-audit` | `$0.01` | `package` (req), `ecosystem` (`npm`/`pypi`/`cargo`), `version` (opt) | Pre-install npm/PyPI/Cargo OSV vulnerability scan, OpenSSF Scorecard, package age (slopsquatting risk), SLSA & install hooks |
| `GET /v1/net/domain-trust` | `$0.01` | `domain` (req, domain or IDN e.g. `stripe.com`) | Cloudflare 1.1.1.2 malware sinkhole, DNSSEC, SPF lookup/PermError, RFC 7489 subdomain DMARC (`sp=`/`pct=`), RFC 8659 CAA, HTTP/3 ECH, DANE TLSA, Punycode IDN homograph flags & RDAP age/expiry/holds |
| `GET /v1/sec/cve-triage` | `$0.01` | `cve` (req, e.g. `CVE-2024-3094`) | Active exploitation urgency combining CISA KEV status, FIRST.org 30-day EPSS probability, CVSS & OSV fixed versions |
| `GET /v1/oss/runtime-eol` | `$0.005` | `product` (req, e.g. `nodejs`, `python`, `postgresql`), `cycle` (opt, e.g. `20`) | Deterministic End-of-Life (EOL), active support, LTS status, latest patch & recommended upgrade cycle |
| `GET /v1/ai/model-audit` | `$0.01` | `model` (req, e.g. `Qwen/Qwen2.5-7B-Instruct`) | Hugging Face commercial & conditional license terms, safetensors/GGUF vs unsafe pickle & `trust_remote_code` flags, GGUF quants/context & VRAM sizing |

### World Pack (`/mcp/world` / `--pack world`)

| Endpoint | Price (USDC) | Query Params | Best Used For |
| --- | --- | --- | --- |
| `GET /v1/aviation/airport-delays` | `$0.01` | `airport` (req, IATA e.g. `JFK`/`LHR` or ICAO e.g. `KJFK`/`EGLL`) | NOAA AviationWeather METAR/TAF/SIGMET flight category, 6h/12h TAF trend, LLWS, fog/icing, staleness + U.S. FAA NAS Ground Stops & Closures |
| `GET /v1/maritime/port-conditions` | `$0.01` | `port` (UN/LOCODE or name e.g. `NLRTM`, `SGSIN`, `USLAX`) or `lat`+`lon` | Harbor-approach wave height, swell period, current speed, wind gusts, WMO Douglas sea state & sea/wind condition + U.S. NOAA tides/buoys |
| `GET /v1/space/weather-gnss` | `$0.01` | `lat` (opt, `-90..90`) | NOAA SWPC R/S/G scales, Kp forecast, solar wind `Bz` & NOAA 10.7 cm solar radio flux (`F10.7`) -> GNSS, compass, HF/SATCOM & LEO drag disturbance levels |
| `GET /v1/geo/hazard-brief` | `$0.015` | `lat`+`lon`, `iata`, or U.S. `address`, plus `radius_km` (25–500) & opt `zip` | Multi-agency physical hazard brief: UN/EU GDACS alerts, USGS seismic 30d, NASA EONET wildfires/storms, MET Norway & U.S. EPA TRI |
| `GET /v1/travel/destination-brief` | `$0.01` | `country` (req, ISO-2/3 or name e.g. `JP`, `UA`, `Japan`) | GOV.UK FCDO foreign travel advisory compression (`95 KB -> ~1.5 KB`) + active GDACS disasters |
| `GET /v1/solar/site-window` | `$0.01` | `lat`+`lon` or `iata`, opt `date` (`YYYY-MM-DD`), `max_wind_ms` (`1..25`), `daylight_only` (`true`/`false`), `min_temp_c` (`-40..40`) | NASA POWER PV climatology & daytime-weighted 7d yield, 1h-sliced wind/daylight/icing operating windows (MET Norway) & exact UTC civil twilight |
| `GET /v1/energy/grid-carbon` | `$0.005` | `region` (req, 27 European ISO-2 codes e.g. `DE`, `NL`, `FR`), `duration_hours` (1–12, default 2) | Live Fraunhofer ISE Energy-Charts renewable share % & highest-renewable upcoming window across 27 European grids |

### Commerce Pack (`/mcp/commerce` / `--pack commerce`)

| Endpoint | Price (USDC) | Query Params | Best Used For |
| --- | --- | --- | --- |
| `GET /v1/commerce/vat-verify` | `$0.01` | At least one of `vat` (`EU-27 + XI`), `iban`, `bic`, `lei`, plus opt `country` | Live EU Commission VIES B2B VAT lookup (`502` fail-closed on `MS_UNAVAILABLE`), 90-country IBAN `MOD 97-10` + SEPA, GLEIF BIC bank resolution & country-mismatch flags |
| `GET /v1/entity/company-verify` | `$0.01` | At least one of `query`, `lei`, `cik`, `bic`, `isin`, plus opt `country` | Global corporate registry lookup combining GLEIF LEI status & direct/ultimate parents, Wikidata domain/ticker, SEC EDGAR submissions & USAspending federal awards |
| `GET /v1/consumer/safety-recall` | `$0.01` | `query` (req), `brand` (opt), `category` (`all`/`consumer`/`food`/`drug`/`device`) | U.S. CPSC product/toy/appliance recalls + openFDA Class I–III food/drug/device enforcement with ongoing-status & injury severity ranking |
| `GET /v1/gov/regulatory-pulse` | `$0.01` | At least one of `query`, `agency` (`sec`, `fda`, `epa`, etc.), or `significant_only=true`, plus opt `type` & `limit` | U.S. Federal Register final rules, proposed rulemakings, open public comment countdowns & effective-date deadlines |
| `GET /v1/macro/country-risk` | `$0.01` | `country` (req, ISO-2/3 or name e.g. `NL`, `BRA`, `Japan`) | World Bank sovereign macro resilience + Worldwide Governance Indicators (`0–100` Rule of Law, Political Stability, Corruption Control) & FX reserve cover |

### Research Pack (`/mcp/research` / `--pack research`)

| Endpoint | Price (USDC) | Query Params | Best Used For |
| --- | --- | --- | --- |
| `GET /v1/science/citation-verify` | `$0.005` | `doi` (or `arXiv:...`) or `query`, plus opt `expected_title`, `expected_author`, `expected_year` | Verifying academic DOIs & arXiv preprints via Crossref Polite Pool + DataCite + Retraction Watch (`exists`, `is_retracted`, swapped-DOI mismatch flags) |
| `GET /v1/chem/hazard-profile` | `$0.01` | `query` (req, chemical name, CAS RN e.g. `71-43-2`, CID, or InChIKey) | NIH PubChem compound properties + GHS/ECHA hazard pictograms, H/P-codes, Signal word & CMR/flammability flags (`112 KB -> ~1.5 KB`) |
| `GET /v1/bio/drug-trial-brief` | `$0.015` | At least one of `drug`, `nct`, `condition`, plus opt `phase` (`PHASE2_3` default) & `limit` | ClinicalTrials.gov v2 active Phase 2/3 primary completion catalysts (with `upstream_data_timestamp`) + NIH RxNav/RxNorm normalized ingredients, brands & FDA EPC classes |

*All endpoints live under `https://exactjson.com`.*

## Discovery, Legal & Health (Free)

- Terms of Service (HTML & downloadable `GET /terms.md` / `Accept: text/markdown`): `GET https://exactjson.com/terms`
- Privacy Policy (GDPR Art. 13): `GET https://exactjson.com/privacy`
- Data Sources & Attributions: `GET https://exactjson.com/attributions`
- x402 Manifest: `GET https://exactjson.com/.well-known/x402` (alias: `/.well-known/x402.json`)
- RFC 9727 API Catalog: `GET https://exactjson.com/.well-known/api-catalog`
- MCP Server Card: `GET https://exactjson.com/.well-known/mcp/server-card.json`
- A2A Agent Card: `GET https://exactjson.com/.well-known/agent-card.json` (alias: `/.well-known/agent.json`)
- OpenAPI 3.1: `GET https://exactjson.com/openapi.json`
- Agent Guide: `GET https://exactjson.com/llms.txt`
- Health: `GET https://exactjson.com/health` (check `paused: false` before batch jobs)
