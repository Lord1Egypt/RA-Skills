# Verified delivery case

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
