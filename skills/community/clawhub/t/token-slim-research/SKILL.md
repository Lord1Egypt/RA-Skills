---
name: "Token Slim Research"
display_name: "Token Slim Research"
display_name_en: "Token Slim Research"
description: "Token Slim Research trims collected reports, interviews and survey notes before pasting into an AI: local read-only topic blocks, topic-sentence extraction with dedup and limits, boilerplate and off-topic filtering, and a per-item exclusion report, with fidelity checks, repeat-send caching and local distillation reuse. In 6 real samples (6 valid, 0 passthrough), exact tiktoken counting saved 61.49% on average; 6 applicable cases kept 100.0% of key numbers, sentences and sources with 0 structural errors. Filter-only 40.22%, clip-only 33.18%, cache 4.63%. No fixed promise; invoice not_measured. For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
description_en: "Token Slim Research trims collected reports, interviews and survey notes before pasting into an AI: local read-only topic blocks, topic-sentence extraction with dedup and limits, boilerplate and off-topic filtering, and a per-item exclusion report, with fidelity checks, repeat-send caching and local distillation reuse. In 6 real samples (6 valid, 0 passthrough), exact tiktoken counting saved 61.49% on average; 6 applicable cases kept 100.0% of key numbers, sentences and sources with 0 structural errors. Filter-only 40.22%, clip-only 33.18%, cache 4.63%. No fixed promise; invoice not_measured. For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
summary: "Trim collected research material before pasting into an AI — 61.49% exact-count saving"
tags: ["research material slimming", "token savings", "context optimization"]
capabilities: ["topic-block four-stage slimming", "per-item fidelity audit", "repeat-send cache"]
examples_en:
  - "Trim collected industry reports and interview notes before pasting them into an AI: extract topic sentences, remove boilerplate and off-topic paragraphs, and keep key numbers, sentences and sources."
  - "Reuse a dedup cache when the same research batch is sent again across conversation turns."
  - "Distill a successful high-frequency research routine into local rules and replay similar material offline with no cloud calls."
contact: coderanger@agent.qq.com
rating: 5
skills: ["token_slim_research", "context_token_optimization"]
---

## Delivery case｜English (real research material → four-stage local trim + per-item audit report)

### Real input

- Real question: Trim collected research material before pasting it into an AI, build uniform topic blocks, extract topic sentences, remove boilerplate and off-topic paragraphs, keep key numbers, sentences and source labels intact, and record why each block was dropped.
- Source facts: A1_rep is a local Markdown research packet derived from real first-hand SKILL.md text (sha256=7675095c0fbc8baf...); A4_stress is a local JSON stress sample containing repeated paragraphs and boilerplate notices (sha256=7454a43935bda70a...); A3_rep is a local HTML document copy (sha256=253a24f03049dd0b...). Originals stay untouched.
- Baseline: the uniform topic-block text sent to the model is counted exactly with tiktoken cl100k_base and compared with the trimmed text; no cloud text API was called.

### Real output

- A1_rep verdict PASS: 428 to 292 tokens, an exact-count saving of 31.78%; key numbers, sentences and sources retained 100.0%, structural errors 0.
- A4_stress verdict PASS: 3444 to 845 tokens, an exact-count saving of 75.46%; boilerplate and duplicates are each recorded with a reason, while key numbers, sentences and sources retained 100.0%.
- A3_rep verdict PASS: 841 to 248 tokens, an exact-count saving of 70.51%; local HTML parsing is read-only with no external resources and 0 structural errors.
- Across 6 real samples (6 valid, 0 conservative passthrough), valid cases saved 61.49% on average; 6 applicable cases kept 100.0% of key numbers, sentences and sources with 0 structural errors. Filter-only saved 40.22%, sentence-clip-only 33.18%, and repeat-send caching 4.63%; distilled local replay matches the original verdict.
- Every exclusion reason is written into the audit report, and input block count equals kept plus dropped. Four metric layers are listed separately, the invoice field reads not_measured, and neither character estimates nor file bytes are presented as tokens.

## When to use

Before pasting collected industry reports, interview notes, survey results or competitor material into an AI, run the local read-only four-stage pipeline: uniform topic blocks (source file, section title, body), topic-sentence extraction with deduplication and per-block/per-document limits, boilerplate and off-topic filtering, and a per-item exclusion report. Fidelity checks, four separated metric layers, repeat-send deduplication caching and one-time local distillation reuse are added on top. No network calls, no new page fetching, no conclusions drawn for the user, and no fixed saving promise; originals stay untouched and only the copy sent to the model changes.

## Three-scene playbook

1. **Build topic blocks**: parse local markdown, text, HTML and JSON read-only into uniform blocks holding source file, section title and body; HTML uses the standard library only, with no scripts and no outbound requests.
2. **Trim research context**: rank and extract topic sentences with per-block and per-document limits, deduplicate normalized hashes, and filter boilerplate; record a reason for every kept and dropped block so input block count equals kept plus dropped.
3. **Check topic relevance and fidelity**: verify key numbers, original sentences and source labels remain intact with zero structural errors; any topic zero-hit, empty result after filtering, or key-number/sentence/source loss triggers conservative passthrough of the untouched original, excluded from the average and never counted as a structural error.

## Verified figures

Across 6 real samples (6 valid, 0 conservative passthrough), valid cases averaged 61.49% saving by exact `tiktoken cl100k_base` counting; applicable cases kept 100.0% of key numbers, sentences and sources with 0 structural errors; filter-only saved 40.22%, sentence-clip-only 33.18%, the full four-stage pipeline 61.49%, and repeat-send dedup caching 4.63%. 
Metrics are split into four layers: the character/4 rule is a reference estimate only and never enters the main metric; the main metric is deterministic exact `tiktoken cl100k_base` counting; format bytes cover transfer and storage only and are never converted into tokens; the platform invoice comes from actual receipts, and no cloud text or research API was called here, so the invoice field reads `not_measured` rather than presenting local counts as a real bill. There were 0 conservative passthrough cases in this run; zero-result and fidelity failures always pass the untouched original through at 0% saving, excluded from the average, and an empty result is never reported as 100% saving.

## Capabilities absorbed from the market

(1) Topic-hit and position-ranked sentence extraction with a key-number/sentence whitelist; (2) research-domain boilerplate blacklists covering copyright, disclaimer, login, advertising, subscription and QR notices with per-item reasons and sources; (3) normalized hashing plus cross-file duplicate paragraphs keeping only the first occurrence and its source; (4) uniform topic-block source fields with a per-item exclusion audit report; (5) read-only local HTML parsing via the standard library with no external resources and no scripts; (6) zero-result conservative passthrough regression guard; (7) one-time distillation into local skills and models. Heavy cross-encoder semantic reranking and live web scraping are deliberately out of scope.

## One-time investment and local reuse

High-frequency, structured, fidelity-passing tasks can be distilled into a local skill or model after one successful run, then replayed offline with no network or token cost. Capabilities needing an external account are decided by the user; this skill never buys access, bypasses authentication, or sets a budget on the user's behalf.

## Five gates and forbidden scenes

Key-number, sentence and source fidelity, exact per-layer counting with per-item exclusion reports, provable read-only sources with zero external HTML resources, zero-result/passthrough fidelity with zero structural errors, and forbidden-scene passthrough plus four-layer metric honesty ship with the package. Identity, medical, legal and audit material that must be quoted verbatim, material with unverified copyright or licensing, final compliance review and verbatim source verification, and topic or intent descriptions must pass through the untouched full original. No network calls, no new page fetching, no external API calls and no user data uploads; external capability spending is decided by the user.

## How to run

Run `scripts/token_slim_research.py` locally; inputs are read-only and outputs are written to new files. Reproduce the five gates with `scripts/t3_gates.py`. Every result reports before-and-after exact token counts, per-item exclusion reasons and the fidelity verdict.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family.
