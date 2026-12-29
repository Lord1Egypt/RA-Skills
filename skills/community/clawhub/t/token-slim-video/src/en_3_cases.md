# Verified delivery case

### Real input

- Real question: Read the key numbers and retention figures from this chart screen capture, convert offline to text first, and decide whether frames need to be read; for a seamless loop, select semantic representative frames only.
- Source facts: A2_rep is a real chart frame-sequence screen capture with Chinese labels and digits (source image sha256=b5ae55a9213fe5d4...; video sha256=b2cde72ede11cca1...); A1_stress is a low-resolution seamless motion loop at 568x320, 10.25s, with sha256 recorded per sample.
- Baseline: a full high-tier visual pass costs 2890 tokens; low-tier screening plus high-tier reading of hit segments follows published video pricing formulas, with key-number and structural checks.

### Real output

- A2_rep verdict PASS: full high-tier 2890 tokens versus two-stage 953 tokens, a deterministic 67.02% saving under the official formula; key-number retention 100.0%, structural errors 0.
- A1_stress verdict PASS: 6 representative frames, 62.6% saving; no readable text, so offline OCR-to-text is marked applicable=false and excluded from the text-saving average.
- Across 6 real samples (6 valid, 0 conservative passthrough): average two-stage saving 64.07%, 100.0% key-number retention on text-bearing applicable cases (text-free cases separated; the 33.33% all-case average is never claimed as 100%), 0 structural errors; offline OCR-to-text saves 81.97% on the 2 applicable cases, representative frames 60.95%, partial-window video edit 77.46%, near-duplicate batch dedup 66.67%, and draft-to-final generation budget 48.46%.
- Originals stay untouched; only the copy sent to the model changes. All figures come from the single source of truth; no cloud video API was called, so the invoice field reads not_measured and formula output is never presented as a real invoice.
