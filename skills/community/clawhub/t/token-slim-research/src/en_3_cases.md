# Verified delivery case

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
