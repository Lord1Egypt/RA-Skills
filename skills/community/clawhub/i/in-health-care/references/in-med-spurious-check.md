---
name: in-med-spurious-check
description: Check CDSCO not-of-standard-quality and spurious drug alerts for a medicine batch (NSQ, nakli dawai, batch number, CDSCO alert).
homepage: https://cdsco.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://cdsco.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Check medicine batch alert

## When to use

- "ye dawai nakli to nahi hai"
- "Is this batch in the CDSCO not of standard quality list?"
- "Dawai ka batch number alert me hai kya"

## What you need

The medicine name, manufacturer, batch number and expiry date from the strip or box. A clear photo works.

## Steps

1. Read the name, manufacturer and batch number from the pack and confirm them with the user.
2. Open https://cdsco.gov.in/ in the OpenClaw browser and find the monthly NSQ or spurious drug alerts pages.
3. Open the latest alert lists, and the earlier ones if the user bought it a while ago. Search each list for the medicine name and the batch number.
4. If found, read out the alert as written: product, batch, manufacturer and reason. Tell the user to stop using that batch and to return it to the chemist; do not diagnose harm.
5. If not found, say that this only means it is not in the lists you checked, not that it is genuine. Suggest buying from a licensed chemist and keeping the bill.
6. The lists are large PDFs or tables; if one will not load, say which one failed.
7. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say 'listed', 'not found in the lists checked' or 'could not check', with the list names and months.

## Sources

https://cdsco.gov.in/
