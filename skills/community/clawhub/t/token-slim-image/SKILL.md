---
name: "Token Slim Image"
display_name: "Token Slim Image"
display_name_en: "Token Slim Image"
description: "Token Slim Image cuts visual tokens and wasted retries across image generation, editing and recognition using published vision pricing formulas. Across 6 real samples: 5 valid, 1 conservative passthrough for dense small text, 57.49% average saving under the official two-stage route, 100.0% key-number retention on valid cases, 0 structural errors. Offline OCR-to-text saves 60.99% where text exists; batch near-duplicate dedup saves 72.29%. Originals and final deliverables stay untouched; figures are deterministic formula calculations, not a cloud invoice.For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
description_en: "Token Slim Image cuts visual tokens and wasted retries across image generation, editing and recognition using published vision pricing formulas. Across 6 real samples: 5 valid, 1 conservative passthrough for dense small text, 57.49% average saving under the official two-stage route, 100.0% key-number retention on valid cases, 0 structural errors. Offline OCR-to-text saves 60.99% where text exists; batch near-duplicate dedup saves 72.29%. Originals and final deliverables stay untouched; figures are deterministic formula calculations, not a cloud invoice.For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family."
summary: "Cut visual tokens before an AI reads your images — 57.49% average saving by published formulas"
tags: ["image slimming", "token savings", "vision input"]
capabilities: ["vision token estimate", "three-scene preprocessing", "offline OCR to text"]
examples_en:
  - "Which key numbers appear in this 1200x780 chart screenshot? Triage at low tier and keep the original untouched."
  - "Extract the numbers with offline OCR into text before sending to a model, then compare tokens and key digits."
  - "Estimate tier and count before generating; use draft tier first and raise quality only for the final image."
contact: coderanger@agent.qq.com
rating: 5
skills: ["token_slim_image", "vision_token_optimization"]
---

## Delivery case｜Chart screenshot → low-tier triage + offline OCR to text + field crop

### Real input

**Real input**｜Question: Which key numbers and retention figures appear in this chart?

```text
40.47%  average saving across 5 valid samples
100.0%  key information retained verbatim
0       structural equivalence errors
```

### Real output

｜Offline OCR recognized 15 lines, 319 text tokens via cl100k_base, with 100.0% key-number retention. Official two-stage patch routing cut 1140 vision tokens to 176 (84.56% saving). Single-field crop isolated "40.47%" at 16 Anthropic-standard tokens versus 1204 for the full image. Original files and final deliverables stay untouched. Across 6 real samples, 5 valid and 1 conservative passthrough, the official two-stage route averaged 57.49% saving, 100.0% key-number retention on valid cases, and 0 structural errors. Figures are deterministic calculations from published pricing formulas; the platform invoice is not measured here.

## When to use

Use before feeding images to a vision-capable model, or when asking a model to generate or edit images. Follow the target model's published vision pricing formula to pick a cheaper input that keeps key details. Original files and final deliverables always stay untouched; only the copy sent to the model changes.

## Three-scene playbook

1. **Image generation (output side)**: estimate tier and image count before generating; use draft tier first and raise quality for the final image. Fix the prompt before retrying failures, and prefer vector or markup structure where a bitmap is unnecessary.
2. **Image editing (multi-round uploads)**: send only the changed region or mask instead of the whole image, cache intermediate results, and avoid re-uploading the same picture across conversation turns.
3. **Recognition and screenshots (input side)**: use a two-stage route under the target model's tier ceiling (high-tier triage, low-tier reading); for text-bearing images, run offline OCR to text or crop a single field group; deduplicate near-identical images in a batch before submission.

## Verified figures

Across 6 real samples (5 valid, 1 conservative passthrough for dense small text), the official two-stage route averaged 57.49% saving, with 100.0% key-number retention on valid cases and 0 structural errors; OCR-to-text on text-bearing cases saved 60.99%, single-field crop saved 97.73%, local edit saved 97.73%, and batch deduplication saved 72.29%. 
Metrics are split into four layers: formula-derived vision tokens are deterministic calculations from published pricing formulas; OCR-to-text uses offline recognition with real tokenizer counts; format bytes cover transfer and storage only and are never converted into tokens; the platform invoice comes from actual receipts, and no cloud vision API was called here, so the invoice field reads `not_measured` rather than presenting formula output as a real bill.

## Nine capabilities absorbed from the market

(1) Automatic local toolchain selection; (2) 12-format batch preprocessing; (3) dual pixel-and-size constraints derived from the target model tier; (4) screenshot readability enhancement with uncertain-character flags; (5) one-time investment distillation into local skills and models; (6) pre-generation estimate plus draft-to-final routing and vector substitution; (7) edit dry-run reporting with a real-token report field; (8) parallel scheduling and near-duplicate deduplication; (9) pre-submission limit interception and trigger advice. Open-ended cloud image generators, external accounts and metered channels, and information-dropping image removal are deliberately out of scope.

## One-time investment and local reuse

High-frequency, structured, fidelity-passing tasks can be distilled into a local skill or model after one successful run, then replayed offline with no network or token cost. Capabilities needing an external account are decided by the user; this skill never buys access, bypasses authentication, or sets a budget on the user's behalf.

## Five gates and forbidden scenes

Small-text fidelity, OCR consistency and applicability, lossless and artifact checks, zero structural-error regression with conservative fallback, and forbidden-scene passthrough plus four-layer metric honesty ship with the package. Identity documents, medical and legal evidence, and unverified copyright material must pass through untouched. Open-ended aesthetic generation and complex multi-round retouching are not claimed as locally free. Failed retry waste and high-tier generation counts still consume budget. Authentication is never bypassed, and user spending is never dictated. Dense small-text images that fail fidelity fall back to the original file, excluded from averages and not counted as structural errors.

## How to run

Run `scripts/token_slim_image.py` locally; source images are read-only and outputs are written to new files. For offline text recognition, compile `scripts/ocr_local.swift` into a local executable. Every result reports source size, target formula tier, before-and-after token calculation and fidelity checks so it can be reproduced.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router. For picking a more economical model, use the model selection and model advisor skills from the same family.
