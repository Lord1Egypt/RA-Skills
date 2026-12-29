---
name: "Token Slim Search"
display_name: "Token Slim Search"
display_name_en: "Token Slim Search"
description: "Token Slim Search trims collected search, crawl and RAG results before pasting into an AI: local read-only result cards, query-window snippet clipping, URL/domain dedup and filtering, and a per-item exclusion report, with fidelity checks, repeat-send caching and local distillation reuse. In 6 real samples (4 valid, 2 passthrough), exact tiktoken counting saved 85.61% on average; 4 applicable cases kept 100.0% of key numbers and URLs with 0 structural errors. Filter-only 2.1%, clip-only 16.51%, repeat-send cache 2.1%. No network calls, no fixed promise; invoice not_measured. For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
description_en: "Token Slim Search trims collected search, crawl and RAG results before pasting into an AI: local read-only result cards, query-window snippet clipping, URL/domain dedup and filtering, and a per-item exclusion report, with fidelity checks, repeat-send caching and local distillation reuse. In 6 real samples (4 valid, 2 passthrough), exact tiktoken counting saved 85.61% on average; 4 applicable cases kept 100.0% of key numbers and URLs with 0 structural errors. Filter-only 2.1%, clip-only 16.51%, repeat-send cache 2.1%. No network calls, no fixed promise; invoice not_measured. For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
summary: "Trim collected search results before pasting into an AI — 85.61% exact-count saving"
tags: ["search result slimming", "token savings", "context optimization"]
capabilities: ["four-stage result-card slimming", "per-item fidelity audit", "repeat-send cache"]
examples_en:
  - "Trim collected search results before pasting them into an AI: clip snippets around the query, deduplicate links, and keep key numbers and URLs."
  - "Reuse a dedup cache when the same result batch is sent again across conversation turns."
  - "Distill a successful high-frequency lookup into local rules and replay similar results offline with no cloud calls."
contact: coderanger@agent.qq.com
rating: 5
skills: ["token_slim_search", "context_token_optimization"]
---

## Delivery case｜English (real search results → four-stage local trim + per-item audit report)

### Real input

- Real question: Trim a batch of search results before pasting them into an AI, clip snippets around the query, remove duplicate links and irrelevant domains, keep key numbers and URLs intact, and record why each item was dropped.
- Source facts: A1_rep is a local JSON result-card sample derived from real platform search responses (sha256=1ccfd99d567a8678...); A4_stress is a local TXT stress sample with duplicate links and irrelevant sites (sha256=8005dfb695e01256...); A3_rep is a local HTML result-page copy (sha256=fdac3b4b53ab8440...). Originals stay untouched.
- Baseline: the uniform result-card text sent to the model is counted exactly with tiktoken cl100k_base and compared with the trimmed text; no cloud text API was called.

### Real output

- A1_rep verdict PASS: 2529 to 446 tokens, an exact-count saving of 82.36%; key numbers and URLs retained 100.0%, structural errors 0.
- A4_stress verdict PASS: 2218 to 77 tokens, an exact-count saving of 96.53%; duplicates and irrelevant entries are each recorded with a reason, while key numbers and URLs retained 100.0%.
- A3_rep verdict CONSERVATIVE_PASSTHROUGH: clipping dropped 4 relevant URLs, so the original is passed through conservatively, excluded from the average, and not counted as a structural error.
- Across 6 real samples (4 valid, 2 conservative passthrough), valid cases saved 85.61% on average; 4 applicable cases kept 100.0% of key numbers and URLs with 0 structural errors. Filter-only saved 2.1%, snippet-clip-only 16.51%, and repeat-send caching 2.1%; distilled local replay matches the original verdict.
- Every exclusion reason is written into the audit report, and input count equals kept plus dropped. Four metric layers are listed separately, the invoice field reads not_measured, and neither character estimates nor file bytes are presented as tokens.

## When to use

Before pasting collected search, crawl or RAG results into an AI, run the local read-only four-stage pipeline: uniform result cards, query-window snippet clipping with relevance ranking, URL-normalized dedup and domain filtering, and a per-item exclusion report. Fidelity checks, four separated metric layers, repeat-send deduplication caching and one-time local distillation reuse are added on top. No network calls, no new page fetching; originals stay untouched and only the copy sent to the model changes.

## Three-scene playbook

1. **Build result cards**: parse local json, jsonl, html and txt read-only into uniform cards holding title, URL and snippet; HTML uses the standard library only, with no scripts and no outbound requests.
2. **Trim result context**: clip snippets around the query, rank and limit items, deduplicate normalized URLs, and filter domain allow/block lists; record a reason for every kept and dropped item so input count equals kept plus dropped.
3. **Check relevance and fidelity**: verify query-hit sentences, key numbers and URLs remain intact with zero structural errors; any key-number or URL loss, or an empty result after filtering, triggers conservative passthrough of the untouched original, excluded from the average and never counted as a structural error.

## Verified figures

Across 6 real samples (4 valid, 2 conservative passthrough), valid cases averaged 85.61% saving by exact `tiktoken cl100k_base` counting; applicable cases kept 100.0% of key numbers and URLs with 0 structural errors; filter-only saved 2.10%, clip-only 16.51%, the full four-stage pipeline 85.61%, and repeat-send dedup caching 2.10%. 
Metrics are split into four layers: the character/4 rule is a reference estimate only and never enters the main metric; the main metric is deterministic exact `tiktoken cl100k_base` counting; format bytes cover transfer and storage only and are never converted into tokens; the platform invoice comes from actual receipts, and no cloud text or search API was called here, so the invoice field reads `not_measured` rather than presenting local counts as a real bill. Conservative passthrough cases are recorded at 0% saving and excluded from the average; an empty result is never reported as 100% saving.

## Capabilities absorbed from the market

(1) Per-item fidelity retention checks for query-hit sentences, URLs and key numbers with before/after records; (2) four separated metric layers with exact token counts per route; (3) per-item exclusion reports with explicit reason codes; (4) read-only local HTML result-card parsing via the standard library, dropping navigation and empty snippets; (5) repeat-send deduplication caching; (6) zero-result conservative passthrough regression guard; (7) one-time distillation into local skills and models. Cross-encoder semantic reranking and live web scraping are deliberately out of scope due to heavy dependencies and the read-only boundary.

## One-time investment and local reuse

High-frequency, structured, fidelity-passing tasks can be distilled into a local skill or model after one successful run, then replayed offline with no network or token cost. Capabilities needing an external account are decided by the user; this skill never buys access, bypasses authentication, or sets a budget on the user's behalf.

## Five gates and forbidden scenes

Key-number and URL fidelity, exact per-route counting and per-item exclusion reports, provable read-only sources with zero external HTML resources, zero-result/passthrough fidelity with zero structural errors, and forbidden-scene passthrough plus four-layer metric honesty ship with the package. Compliance, legal or audit retrieval records that must be quoted verbatim, and web pages or caches with unverified copyright, must pass through the untouched full original. Final sign-off on what is pasted into a model uses the full original.

## How to run

Run `scripts/token_slim_search.py` locally; inputs are read-only and outputs are written to new files. Reproduce the matrix and five gates with `scripts/run_t2_matrix.py` and `scripts/t3_gates.py`. Every result reports before-and-after exact token counts, per-item exclusion reasons and the fidelity verdict.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family.
