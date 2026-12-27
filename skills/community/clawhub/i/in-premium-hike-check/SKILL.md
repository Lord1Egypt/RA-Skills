---
name: in-premium-hike-check
description: Explain why a health insurance premium went up at renewal and what to do (premium hike, renewal notice, deductible, port, mediclaim)
homepage: https://irdai.gov.in
metadata:
  {
    "openclaw": { "emoji": "📈" },
    "india":
      {
        "area": "credit-insurance",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "families"],
        "evidence": "https://irdai.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Health premium hike at renewal

## When to use

- "premium itna kyun badh gaya?"
- "Why did my health insurance premium increase this year?"
- The user sends a renewal notice and asks about the new amount.

## What you need

The renewal notice PDF and, if possible, last year's premium receipt.
Ask for ages of insured members and the sum insured.

## Steps

1. Read the notice: old and new premium, GST, sum insured, age band, loading and any add-ons.
2. Split the change into parts shown in the document: base premium change, age-band move, GST and loading. Say what is not shown.
3. Explain common causes in plain words: a move to a higher age band, a general insurer price revision, a claim-based loading, higher sum insured. Say which ones the notice supports.
4. List options: keep the policy, raise the deductible or co-pay if the insurer offers it, lower the sum insured (with care), or port to another insurer.
5. For porting use the `in-port-health-policy` skill. Mention that the new insurer may decline.
6. Tell the user to ask the insurer in writing to explain the hike if it is unclear; for complaints link https://irdai.gov.in.
7. Do not recommend dropping cover for elders without a professional's advice.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep health details or policy numbers beyond the last four digits.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://irdai.gov.in
