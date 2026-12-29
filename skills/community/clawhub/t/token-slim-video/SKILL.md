---
name: "Token Slim Video"
display_name: "Token Slim Video"
display_name_en: "Token Slim Video"
description: "Token Slim Video cuts visual tokens across video generation, editing and understanding using published vision pricing formulas: two-stage screening, semantic representative frames, offline OCR-to-text and near-duplicate dedup. Across 6 real samples: 6 valid, 0 conservative passthrough, 64.07% average saving under the official two-stage route, 100.0% key-number retention on valid cases, 0 structural errors. Offline OCR-to-text saves 81.97% where text exists. Originals stay untouched; figures are deterministic formula calculations, not a cloud invoice.For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
description_en: "Token Slim Video cuts visual tokens across video generation, editing and understanding using published vision pricing formulas: two-stage screening, semantic representative frames, offline OCR-to-text and near-duplicate dedup. Across 6 real samples: 6 valid, 0 conservative passthrough, 64.07% average saving under the official two-stage route, 100.0% key-number retention on valid cases, 0 structural errors. Offline OCR-to-text saves 81.97% where text exists. Originals stay untouched; figures are deterministic formula calculations, not a cloud invoice.For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
summary: "Cut visual tokens before an AI reads your videos — 64.07% average saving by published formulas"
tags: ["video slimming", "token savings", "vision input"]
capabilities: ["video token estimate", "three-scene preprocessing", "offline transcript"]
examples_en:
  - "Which key numbers appear in this 10-second chart capture? Screen at low tier, read hit segments, keep the original untouched."
  - "Convert captioned clips to text offline before sending to a model, then compare tokens and key digits."
  - "Estimate tier, clip count and retry budget before generating; use draft tier first and raise quality for the final cut."
contact: coderanger@agent.qq.com
rating: 5
skills: ["token_slim_video", "vision_token_optimization"]
---

## Delivery case｜Chart frame capture → two-stage route + offline transcript + representative frames

### Real input

- Real question: Read the key numbers and retention figures from this chart screen capture, convert offline to text first, and decide whether frames need to be read; for a seamless loop, select semantic representative frames only.
- Source facts: A2_rep is a real chart frame-sequence screen capture with Chinese labels and digits (source image sha256=b5ae55a9213fe5d4...; video sha256=b2cde72ede11cca1...); A1_stress is a low-resolution seamless motion loop at 568x320, 10.25s, with sha256 recorded per sample.
- Baseline: a full high-tier visual pass costs 2890 tokens; low-tier screening plus high-tier reading of hit segments follows published video pricing formulas, with key-number and structural checks.

### Real output

- A2_rep verdict PASS: full high-tier 2890 tokens versus two-stage 953 tokens, a deterministic 67.02% saving under the official formula; key-number retention 100.0%, structural errors 0.
- A1_stress verdict PASS: 6 representative frames, 62.6% saving; no readable text, so offline OCR-to-text is marked applicable=false and excluded from the text-saving average.
- Across 6 real samples (6 valid, 0 conservative passthrough): average two-stage saving 64.07%, 100.0% key-number retention on text-bearing applicable cases (text-free cases separated; the 33.33% all-case average is never claimed as 100%), 0 structural errors; offline OCR-to-text saves 81.97% on the 2 applicable cases, representative frames 60.95%, partial-window video edit 77.46%, near-duplicate batch dedup 66.67%, and draft-to-final generation budget 48.46%.
- Originals stay untouched; only the copy sent to the model changes. All figures come from the single source of truth; no cloud video API was called, so the invoice field reads not_measured and formula output is never presented as a real invoice.

## When to use

Use before feeding videos, screen captures or clips to a vision-capable model, or when asking a model to generate or edit video. Follow the target model's published video pricing basis to pick a cheaper input that keeps key actions, captions and digits. Originals and final deliverables always stay untouched; only the copy sent to the model changes.

## Three-scene playbook

1. **Video generation (output side)**: estimate resolution tier, clip count and retry budget before generating; use draft tier first and raise quality for the final cut. Fix the intent description before retrying failures.
2. **Video editing (multi-round uploads)**: send only the hit time window or local clip instead of the whole video, cache intermediate results, and avoid re-uploading the same clip across conversation turns.
3. **Video understanding (input side)**: use a two-stage route (low-tier screening, high-tier reading of hit segments); for text-bearing frames, convert offline to text with cross-frame line deduplication; use semantic representative frames for scene changes and motion; deduplicate near-identical clips in a batch.

## Verified figures

Across 6 real samples (6 valid, 0 conservative passthrough), the official two-stage route averaged 64.07% saving; key-number retention on text-bearing applicable cases is 100.0% (4 text-free cases marked applicable=false and separated; the 33.33% all-case average is never claimed as 100%), with 0 structural errors; offline transcript-to-text saves 81.97% on the 2 applicable cases, semantic representative frames 60.95%, partial-window video edit 77.46%, near-duplicate batch dedup 66.67%, and draft-to-final generation budget 48.46%. 
Metrics are split into four layers: formula-derived vision tokens are deterministic calculations from published video pricing formulas (audio encoding not counted, a conservative lower bound); transcript-to-text uses offline recognition with cross-frame deduplication and real tokenizer counts; format bytes cover transfer and storage only and are never converted into tokens; the platform invoice comes from actual receipts, and no cloud video API was called here, so the invoice field reads `not_measured` rather than presenting formula output as a real bill. Compressing MP4 bytes is not equivalent to saving tokens.

## Capabilities absorbed from the market

(1) Timestamp transcript to candidate-frame to edit-decision routing; (2) four frame-budget tiers mapped to the target model's frame and pixel limits; (3) semantic representative frames for scene changes and motion; (4) two-stage low-tier screening plus high-tier reading of hit segments; (5) a configurable adapter for three providers' published video formulas without hardcoding retired rates; (6) offline audio and frame transcription with real tokenizer counts; (7) fidelity gate with PSNR, sharpness, key-number checks and conservative passthrough; (8) near-duplicate hash deduplication and intermediate caching; (9) pre-generation tier, clip and retry budgeting with limit interception, plus a one-time distillation ledger for local skill and model reuse. Open-ended cloud video generators, external accounts and metered channels, and information-dropping frame removal are deliberately out of scope.

## One-time investment and local reuse

High-frequency, structured, fidelity-passing tasks can be distilled into a local skill or model after one successful run, then replayed offline with no network or token cost. Capabilities needing an external account are decided by the user; this skill never buys access, bypasses authentication, or sets a budget on the user's behalf.

## Five gates and forbidden scenes

Key-number and caption fidelity, transcript consistency and applicability, provable frame quality and artifact checks, shot continuity with zero structural errors, and forbidden-scene passthrough plus four-layer metric honesty ship with the package. Identity, medical and legal evidence, unverified copyright material, and final-deliverable compliance reviews must pass through the untouched full original. Low-tier screening and representative frames are for candidate location only; final sign-off uses the full original. Open-ended aesthetic generation and complex multi-round editing are not claimed as locally free, and failed retry waste still consumes budget. Authentication is never bypassed, and user spending is never dictated.

## How to run

Run `scripts/token_slim_video.py` locally; source videos are read-only and outputs are written to new files. For offline text recognition, compile `scripts/ocr_local.swift` into a local executable. Every result reports source duration, resolution, target formula tier, before-and-after token calculation and fidelity checks so it can be reproduced.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family.
