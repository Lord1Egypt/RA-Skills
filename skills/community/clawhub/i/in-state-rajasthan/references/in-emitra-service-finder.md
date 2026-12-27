---
name: in-emitra-service-finder
description: Find which e-Mitra service fits your need, with the documents and fee on the guideline page (e-Mitra services list, e-Mitra charge).
homepage: https://emitra.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗂️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "rural", "shopkeepers"],
        "evidence": "https://emitra.rajasthan.gov.in/emitra/report/guideline",
        "checked": "2026-12-19",
      },
  }
---

# Find an e-Mitra service and fee

## When to use

- "e-Mitra par kaun kaun si service milti hai"
- "income certificate ka e-Mitra charge kitna"
- "Which e-Mitra services can I use for a land record?"

## What you need

What the user wants to get done, such as a certificate, a bill or a form. Ask the district if they also want a kiosk.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://emitra.rajasthan.gov.in/emitra/report/guideline and search or scroll the service list for the user's need.
2. Read the matching service entry: its name, the documents required and the fee line. Quote them exactly and say they are as shown on that page.
3. If several services fit, list them and ask which one the user means.
4. For the nearest kiosk, offer the `in-emitra-kiosk-locator` skill.
5. If the page is down, empty or has changed, give the link at https://emitra.rajasthan.gov.in and ask the user to check at a kiosk. Do not state a fee from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Nothing needs to be stored. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://emitra.rajasthan.gov.in/emitra/report/guideline
https://emitra.rajasthan.gov.in
https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm
