---
name: in-ins-explain-policy
description: Read a motor insurance policy PDF and explain IDV, add-ons, NCB, deductibles and exclusions in plain words (policy samjhao, zero dep, IDV).
metadata:
  {
    "openclaw": { "emoji": "📖" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["owners"],
        "evidence": "https://www.livelaw.in/top-stories/supreme-court-motor-accident-claim-compensation-cases-50-percent-vehicles-in-india-not-insured-remedial-measures-to-be-suggested-308356",
        "checked": "2026-12-19",
      },
  }
---

# Explain my policy

## When to use

- "policy samjhao"
- "zero dep kya hai"
- ""Zero dep kya hota hai, mere policy me hai kya?""

## What you need

The policy PDF or clear photos of its pages.

## Steps

1. Read the document or message the user sends; if it is unreadable, ask for a clearer photo or the PDF.
2. Read: insurer, policy type (third-party only or comprehensive), period, IDV, premium, NCB percentage, deductibles and add-ons.
3. Explain each term in one sentence, then say whether this policy has it. Examples: zero depreciation, engine protect, roadside assistance.
4. List the main exclusions and any conditions printed in the policy, for example driving without a valid licence.
5. Point out anything that looks missing, such as expiry soon or no own-damage cover, and offer `in-ins-renew` or `in-ins-lapse`.
6. Do not recommend an insurer or a plan.

## Privacy

Do not keep the policy number or address. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: policy type, validity and IDV. Then the add-ons and exclusions in short bullets.

## Sources

https://www.livelaw.in/top-stories/supreme-court-motor-accident-claim-compensation-cases-50-percent-vehicles-in-india-not-insured-remedial-measures-to-be-suggested-308356
