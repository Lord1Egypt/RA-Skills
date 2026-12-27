---
name: in-water-bill-phed
description: Check Rajasthan PHED water bill, connection, tanker and complaint (pani ka bill, PHED, water connection, tanker request)
homepage: https://phedmis.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚰", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households"],
        "evidence": "https://phed.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PHED water bill and tanker

## When to use

- "pani ka bill"
- "PHED connection ka bill kitna baaki hai"
- "Water tanker ke liye complaint kaise karein"

## What you need

The consumer or connection number, or the details the PHED page asks for, and the district. Ask for missing items.

## Steps

1. Open https://phedmis.rajasthan.gov.in in the OpenClaw browser and find the water bill, connection or complaint service. Also see https://phed.rajasthan.gov.in for notices.
2. For a bill, enter the consumer number the user gave. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the amount due, bill period, due date and last payment. Report only those figures.
4. For a complaint or tanker, read the form fields, fill only what the user gave, and show the form before submit.
5. If the user wants to pay, follow the Approval section.
6. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs.

## Reply

Reply in the user's language. First line: amount due and due date. Then the next action.

## Sources

https://phedmis.rajasthan.gov.in
https://phed.rajasthan.gov.in
