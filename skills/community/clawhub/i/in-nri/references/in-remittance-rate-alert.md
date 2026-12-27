---
name: in-remittance-rate-alert
description: Watch INR rates against USD, AED or GBP and alert when your target is crossed (exchange rate, dollar rate, USD INR, remittance).
homepage: https://frankfurter.dev
metadata:
  {
    "openclaw": { "emoji": "📈" },
    "india":
      {
        "area": "nri",
        "access": "public_page",
        "languages": ["en", "hi"],
        "users": ["nris"],
        "evidence": "https://www.newsonair.gov.in/remittances-by-indians-working-abroad-scale-record-high-of-135-billion-in-fy25/",
        "checked": "2026-12-19",
      },
  }
---

# Exchange rate alert for remittance

## When to use

- "Alert me when USD-INR crosses 90"
- "Dollar 90 ho to batana"
- "AED ka rate kitna hai aaj?"

## What you need

The currency pair (USD, AED or GBP against INR), the target rate, and whether to alert above or below it.

## Steps

1. Fetch the latest rate with web_fetch from https://frankfurter.dev, using the latest-rates endpoint described in its docs, with INR as the target currency. No key is needed.
2. Compare it with the user's target. Say the rate, its date and that these are reference rates, not what a bank or app will offer.
3. For an official cross-check, link https://www.rbi.org.in/scripts/ReferenceRateArchive.aspx.
4. If the user wants an alert, offer a recurring check at a time they pick, and create it only after a yes. Alert once when the rate crosses, then ask whether to keep watching.
5. If the API fails or returns no INR value, say so and use the RBI page link. Do not make up a rate.

## Privacy

Nothing personal is needed. Keep only the pair and target if the user agrees to an alert.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Current rate and date first, then how far it is from the target. Say that the transfer rate can differ.

## Sources

https://frankfurter.dev
https://www.rbi.org.in/scripts/ReferenceRateArchive.aspx
