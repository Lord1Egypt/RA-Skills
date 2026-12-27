---
name: in-pesticide-safety-check
description: Check whether a pesticide is registered with CIB&RC, its waiting period and safety steps (ye dawai sahi hai, pre-harvest interval, pesticide label).
homepage: https://ppqs.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🧪" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://www.icar.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# Is this pesticide approved and safe

## When to use

- "ye dawai sahi hai kya"
- "pre-harvest interval for imidacloprid"
- The user sends a photo of a pesticide label.

## What you need

The pesticide name or a photo of the label (brand, active ingredient, batch, registration number) and the crop it is for.

## Steps

1. If a photo is given, read the label: brand, active ingredient and strength, registration number, batch and expiry date, crop and dose. Tell the user if any is unreadable.
2. Open https://ppqs.gov.in/ with web_fetch and find the CIB&RC registered pesticide lists. The older site cibrc.nic.in did not open in our check, so do not rely on it.
3. Check that the active ingredient is registered and that the crop use matches. Say what the list shows. If the product is not found, say it is not found in the list you could read; do not say it is illegal.
4. Give the pre-harvest interval and safety steps only if the label or the official page states them; quote them. If not stated, tell the user to read the full label and ask the KVK.
5. General safety to say: use gloves and a mask, do not spray against the wind, keep children and animals away, keep the container, do not reuse it for food.
6. If the site is down or changed, say so and link it.

## Privacy

Do not keep the user's photos or batch numbers after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say registered, not found, or unclear for the crop first, then the waiting period if known, then the safety steps.
Answer in the user's language.

## Sources

https://ppqs.gov.in/
https://www.icar.org.in/
