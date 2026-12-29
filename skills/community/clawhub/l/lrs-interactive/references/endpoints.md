# LRS Interactive endpoints

Active profile: market-v2. Base mainnet USDC. The live HTTP 402 quote is authoritative.

| Endpoint | Product | USDC |
| --- | --- | --- |
| `POST /v1/url/verify` | URL Verification | 0.002 |
| `POST /v1/url/metadata` | Webpage Metadata | 0.002 |
| `POST /v1/url/batch` | Batch URL Checker | 0.005 |
| `POST /v1/web/extract` | Web Scraping to Markdown | 0.003 |
| `POST /v1/web/structured` | Structured Data Extraction | 0.004 |
| `POST /v1/web/links` | Webpage Link Extraction | 0.001 |
| `POST /v1/web/batch` | Batch Webpage to Markdown | 0.007 |
| `POST /v1/crypto/price` | Base Token Spot Price | 0.003 |
| `POST /v1/crypto/risk` | Base Token Contract Risk | 0.01 |
| `POST /v1/crypto/portfolio` | Base Wallet Portfolio | 0.005 |
| `POST /v1/crypto/holders` | Base Token Holder Analysis | 0.005 |
| `POST /v1/crypto/liquidity` | Base DEX Liquidity Analysis | 0.005 |
| `POST /v1/crypto/report` | Base Token Research Report | 0.01 |
| `POST /v1/document/text` | PDF Text Extraction | 0.005 |
| `POST /v1/document/tables` | PDF Table Extraction | 0.008 |
| `POST /v1/document/markdown` | PDF to Markdown | 0.003 |
| `POST /v1/search/web` | Web Search | 0.01 |
| `POST /v1/domain/dns` | Domain DNS Lookup | 0.003 |
| `POST /v1/domain/rdap` | RDAP Domain Lookup | 0.004 |
| `POST /v1/domain/technology` | Website Technology Detection | 0.004 |
| `POST /v1/domain/company-site` | Company Website Profile | 0.005 |
| `POST /v1/domain/report` | Domain Intelligence Report | 0.009 |
| `POST /v1/domain/site-change` | Website Change Detection | 0.003 |
| `POST /v1/company/filings` | SEC EDGAR Filings Research | 0.006 |

## URL Verification

Check whether a public citation link is broken and where it redirects. Returns reachability, exact HTTP status, final URL after redirects, redirect chain, content type, elapsed time and errors for one public URL. Validates accessibility, not factual accuracy or phishing risk.

`POST /v1/url/verify`

```json
{
  "url": "https://example.com/"
}
```

## Webpage Metadata

LRS Interactive: Extract webpage metadata for article research and citation preparation: page-declared title, description, author, publication date, site name and canonical URL when available. Includes HTTP reachability, status and redirect provenance. Publisher-declared fields are not independently verified.

`POST /v1/url/metadata`

```json
{
  "url": "https://example.com/"
}
```

## Batch URL Checker

LRS Interactive: Batch URL verification and broken link checking for up to five supplied public URLs in one request. Returns reachability, HTTP status, redirect destinations and per-URL results for website availability checks and research source triage. Checks supplied URLs, not a site crawl.

`POST /v1/url/batch`

```json
{
  "urls": [
    "https://example.com/"
  ]
}
```

## Web Scraping to Markdown

LRS Interactive: Web scraping. Convert a public webpage to clean Markdown for article reading, documentation extraction, web research and retrieval pipelines. Returns extracted static HTML content, page metadata, source URL, redirects and truncation indicators. Static pages only; no JavaScript rendering.

`POST /v1/web/extract`

```json
{
  "url": "https://example.com/"
}
```

## Structured Data Extraction

LRS Interactive: Structured data extraction. Extract structured data from a website: HTML tables with cell spans, JSON-LD and Schema.org declarations, and Open Graph metadata from public static HTML. Structured JSON with source provenance and truncation indicators for data collection and research. No JavaScript rendering.

`POST /v1/web/structured`

```json
{
  "url": "https://api.lrsinteractive.co/docs"
}
```

## Webpage Link Extraction

LRS Interactive: Extract links from a public webpage for research source discovery and link inventories. Returns deduplicated HTML hyperlinks, resolved URLs, anchor text, rel attributes, same-host classification and truncation indicators. No crawling or destination verification.

`POST /v1/web/links`

```json
{
  "url": "https://api.lrsinteractive.co/docs"
}
```

## Batch Webpage to Markdown

Convert multiple public webpages to Markdown in one request. Accepts one to five URLs and extracts static HTML with page metadata, ordered per-page results and errors under shared time and size limits. Fixed price when at least one page yields content; no settlement if all fail. No JavaScript rendering.

`POST /v1/web/batch`

```json
{
  "urls": [
    "https://example.com/"
  ]
}
```

## Base Token Spot Price

LRS Interactive: Base token price lookup. Look up Base mainnet ERC-20 token spot prices in USDC and compare direct USDC pools on Uniswap V2, Uniswap V3 and Aerodrome volatile pools. Returns selected pool, holdings, cross-pool spreads and block provenance. Not a market-wide or executable quote; no settlement without a qualifying snapshot.

`POST /v1/crypto/price`

```json
{
  "token_address": "0x4200000000000000000000000000000000000006"
}
```

## Base Token Contract Risk

LRS Interactive: Base token risk analysis. Analyze Base ERC-20 token contract risk indicators for due diligence: token metadata and supply, bytecode hashes, reported owner/admin roles and pause status, ERC-1967, standard ERC-1167 and legacy ZeppelinOS proxy indicators. Returns evidence with block provenance, not a security audit or safety rating.

`POST /v1/crypto/risk`

```json
{
  "token_address": "0x4200000000000000000000000000000000000006"
}
```

## Base Wallet Portfolio

Look up ETH and ERC-20 token balances and estimated USD values for a Base wallet address. Indexed ERC-20 discovery with independent native and token balance verification, bounded direct USDC pool prices, separate provider USD estimates, allocation and coverage. Up to 50 ERC-20 holdings and five price lookups; partial inventory, not a complete valuation or executable quote.

`POST /v1/crypto/portfolio`

```json
{
  "wallet_address": "0x000000000000000000000000000000000000dead"
}
```

## Base Token Holder Analysis

LRS Interactive: Analyze Base ERC-20 token holder concentration and supply distribution. Up to 20 indexed holder candidates with independently checked on-chain balances and total supply, top 1/5/10/20 sample shares, holder code presence, coverage and block provenance. Address concentration, not beneficial ownership or guaranteed global ranking.

`POST /v1/crypto/holders`

```json
{
  "token_address": "0x4200000000000000000000000000000000000006"
}
```

## Base DEX Liquidity Analysis

LRS Interactive: Analyze Base token liquidity and recent DEX swap activity across up to three eligible direct USDC pools. Returns token balances, estimated pool asset values and distribution, 120/900-block swap counts, gross and directional USDC flows, coverage and block provenance. Sampled pools only; not executable depth or market-wide trading volume.

`POST /v1/crypto/liquidity`

```json
{
  "token_address": "0x4200000000000000000000000000000000000006"
}
```

## Base Token Research Report

LRS Interactive: Comprehensive Base token due diligence report combining price, contract risk observations, holder concentration and DEX liquidity/trading evidence at one pinned block. Includes cross-component consistency checks, consolidated findings and full component results. Bounded samples; not a safety rating or executable quote. All four components required.

`POST /v1/crypto/report`

```json
{
  "token_address": "0x4200000000000000000000000000000000000006"
}
```

## PDF Text Extraction

LRS Interactive: PDF to text. Extract text from a public PDF URL for document research, report reading and indexing. Returns native PDF text page by page, document metadata, SHA256 fingerprint, source provenance and explicit partial coverage. Up to 8 MiB and 50 pages. No OCR or guaranteed reading order; no settlement without useful native text.

`POST /v1/document/text`

```json
{
  "url": "https://www.irs.gov/pub/irs-pdf/fw9.pdf"
}
```

## PDF Table Extraction

LRS Interactive: Extract tables from a public PDF URL for financial statements, reports and tabular data research. Returns native PDF table candidates as JSON rows and columns with source strings, page numbers, bounding boxes, document fingerprint and coverage notes. Ruled, aligned numeric and partially ruled layouts; first 10 pages, up to 20 tables. Heuristic, no OCR or guaranteed completeness; no settlement without a useful table.

`POST /v1/document/tables`

```json
{
  "url": "https://www.federalreserve.gov/publications/files/balance_sheet_developments_report_202412.pdf"
}
```

## PDF to Markdown

LRS Interactive: Convert PDF to Markdown for document research and retrieval pipelines. Extracts native PDF content from a public URL into page-level Markdown with heuristic headings, paragraphs, lists and simple tables, plus source fingerprint, provenance, metadata and explicit coverage notes. First 10 pages; no OCR or guaranteed reading order; no settlement without useful Markdown.

`POST /v1/document/markdown`

```json
{
  "url": "https://www.irs.gov/pub/irs-pdf/fw9.pdf"
}
```

## Web Search

LRS Interactive: Web search. One Mojeek query returns up to 40 ranked URLs, titles, snippets and available timestamps. Country and language boost ranking. Query and preferences go to Mojeek. Avoid sensitive data. Mojeek may retain queries up to 90 days. LRS stores results for recovery. Results are untrusted. Publisher rights apply. Do not build a search index.

`POST /v1/search/web`

```json
{
  "query": "Base documentation",
  "country": "US",
  "language": "en",
  "limit": 10
}
```

## Domain DNS Lookup

LRS Interactive: DNS lookup. Look up address, mail exchanger and nameserver records for a public domain in one request. Each record type reports its status, results and truncation. Useful for checking mail routing and domain configuration. A missing domain can return an NXDOMAIN observation.

`POST /v1/domain/dns`

```json
{
  "domain": "example.com"
}
```

## RDAP Domain Lookup

LRS Interactive: RDAP domain lookup. Look up registry registration, expiration and update events, domain statuses and nameservers. Useful for checking domain age and renewal dates. Supports registrable domains under .com, .net and .org. Registrant contacts are omitted.

`POST /v1/domain/rdap`

```json
{
  "domain": "example.com"
}
```

## Website Technology Detection

LRS Interactive: Website technology detection. Find visible server, framework and generator hints on a public company homepage. Returns selected HTTPS response headers and generator metadata with the source URL. Static HTML only, with no browser rendering or verified technology inventory.

`POST /v1/domain/technology`

```json
{
  "domain": "example.com"
}
```

## Company Website Profile

LRS Interactive: Company website profile and enrichment. Enrich a company domain with the homepage title, description, site name, canonical URL and structured organization names when present. Useful for reviewing leads or suppliers. Fields are site-declared and may be missing. No personal contacts or registry identity verification.

`POST /v1/domain/company-site`

```json
{
  "domain": "example.com"
}
```

## Domain Intelligence Report

LRS Interactive: Domain intelligence and domain research. Research a public company domain in one request using DNS, registry events and homepage profile and technology signals. Useful for lead qualification or supplier due diligence. Each source includes its own status. Unsupported or unavailable sources may leave a partial report.

`POST /v1/domain/report`

```json
{
  "domain": "example.com"
}
```

## Website Change Detection

LRS Interactive: Website monitoring and website change detection. Capture a fingerprint of a public homepage or compare it with one from an earlier request. Useful for monitoring public vendor pages. Returns whether normalized static content changed. The first check returns no change verdict. No stored history, visual diff or JavaScript rendering.

`POST /v1/domain/site-change`

```json
{
  "domain": "example.com"
}
```

## SEC EDGAR Filings Research

LRS Interactive: SEC filings research by company CIK. Find up to twenty recent SEC EDGAR filings for a company by CIK. Returns filed dates, form types, accession numbers and SEC index links. Useful for finding 10-K, 10-Q and 8-K filings in the recent results. No ticker lookup, form filter or historical archive search.

`POST /v1/company/filings`

```json
{
  "cik": "320193",
  "limit": 1
}
```
