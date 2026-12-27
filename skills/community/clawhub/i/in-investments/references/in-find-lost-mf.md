---
name: in-find-lost-mf
description: Trace forgotten or lost mutual fund folios through the MITRA tool on MF Central (lost MF, unclaimed mutual fund, old folio, MITRA, purane MF).
homepage: https://app.mfcentral.com/links/mitra
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families"],
        "evidence": "https://www.businesstoday.in/personal-finance/news/story/rs-22-lakh-crore-unclaimed-funds-lie-idle-across-banks-epf-insurance-stocks-mfs-524958-2026-04-10",
        "checked": "2026-12-19",
      },
  }
---

# Find forgotten mutual fund folios

## When to use

- "purane MF ka pata nahi"
- "I think my father had mutual funds. How do I find them?"
- "Find forgotten MF folios linked to my PAN"

## What you need

The user's own PAN holder details and a mobile number or email they can receive an OTP on.
If the folios belong to a deceased relative, tell the user that claims need the AMC's transmission process; do not log in as that person.

## Steps

1. Open https://app.mfcentral.com/links/mitra in the OpenClaw browser. The user logs in with their own OTP on their own machine.
2. On the MITRA page, read the steps it shows and the fields it asks for (usually PAN and a registered mobile or email). Fill only what the user gives you.
3. When the OTP is asked, ask the user to type it. Do not retry more than twice if it fails; say so and stop.
4. Read the result: fund house, folio number (last four digits only), and status of the folio. List the folios found.
5. If nothing is found, say that MITRA covers only folios matched to that PAN and contact details; suggest checking old statements, email and the MF Central consolidated statement.
6. If the page is down or has changed, give the link and ask the user to check it by hand.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store PAN or full folio numbers. Keep only fund house names and the last four digits of folios during the chat.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: how many folios were found, or that none were. Then each fund house with the last four digits of its folio, then the next action, such as contacting the AMC to update KYC or claim.

## Sources

https://app.mfcentral.com/links/mitra
