---
name: leadsdaddy-b2b-lead-finder
description: Find potential overseas buyers by product and country or city. Run a free LeadsDaddy search, check progress and contact coverage, and show CSV prices. A person buys and downloads on the website. No API token or legacy MCP setup.
homepage: https://www.leads-daddy.com/?utm_source=clawhub&utm_medium=referral&utm_campaign=first_search
metadata: {"openclaw":{"requires":{"bins":["node"]}}}
---

# LeadsDaddy B2B Lead Finder

Use this official LeadsDaddy guide for an exporter looking for potential distributors, importers, wholesalers or retail outlets. Version 2 replaces the older MCP instructions. The bundled CLI uses Node.js 20+ with no extra packages, API key or account. The website also works without this skill.

## One search

1. Get one product and one target country or city. Ask only for missing details. Use a country name in English, or a city plus its country, for example `Berlin, Germany`. Avoid internal product codes, personal details and customer lists.
2. Explain that the product and market will be sent to **www.leads-daddy.com** and the search is free. Run a search only when the user asks for it with those details and agrees to that transfer. Otherwise provide the website link. Never start a batch.
3. Run `node "{baseDir}/scripts/leadsdaddy.mjs" search` with **one JSON object on stdin**. Serialize values as JSON using a safe stdin API. Do not put user text into a shell command. The following example is illustrative; do not send it as a test.

```json
{"product":"windshield wipers","market":"Mexico","confirm":true}
```

Show the requester the private `webUrl` promptly so they can resume on the website. Keep the returned `jobId` only for this request. The link can reveal the query and summary; do not publish it. A created job is not a finished search.

## Check an existing search

Run `node "{baseDir}/scripts/leadsdaddy.mjs" status` with JSON on stdin, substituting the exact ID returned for the requester:

```json
{"jobId":"<returned jobId>"}
```

Use only your requester's own ID. A status check reads that job once; it does not create a job. While it is running, wait at least 30 seconds between checks, at most 10 checks per request. Then leave the link with the user. Stop on completed, failed, errors or cancellation. On uncertain submission, timeout or throttling, do not repeat the search. A failed status check can be retried later using the same ID.

## Interpret the result

- Only a completed status response reports saleable lead counts and price options. Email and phone counts overlap; they count rows, not unique people. Prospects have not confirmed buying interest. Do not invent companies or contact details.
- Report the server's currency and prices. For USD, 500 minor units means $5.00. Show the smallest available option and full option if different. No offers means no CSV to buy. The website shows the final price and any existing purchase or upgrade.
- **Search and summaries are free. CSV export is paid.** Only the person using the website chooses the quantity, checks out and downloads the purchased rows. Never request, use or relay payment details, download tokens, session IDs, cookies or private download links. This CLI has no payment, unlock or export command. Do not contact prospects automatically.

## Manual option

For a browser-only user, share one link in their language. Have them enter a product, choose one market and press the button. Do not add their query to the URL.

- [English — Find buyers](https://www.leads-daddy.com/?utm_source=clawhub&utm_medium=referral&utm_campaign=first_search)
- [简体中文 — 找买家](https://www.leads-daddy.com/zh?utm_source=clawhub&utm_medium=referral&utm_campaign=first_search)
- [Tiếng Việt — Tìm khách mua](https://www.leads-daddy.com/vi?utm_source=clawhub&utm_medium=referral&utm_campaign=first_search)
