---
name: in-neet-score-to-college
description: From a NEET score or rank, category and state, list likely government and private medical colleges (NEET college predictor, MBBS, AIR).
homepage: https://upneet.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "te", "bn"],
        "users": ["parents", "students"],
        "evidence": "https://mcc.nic.in/",
        "checked": "2026-12-19",
      },
  }
---

# NEET score to college list

## When to use

- "NEET 540 pe Bihar mein MBBS mil jayega?"
- "Predict college for AIR 30000"
- "NEET marks ke hisaab se kaun si government college milegi?"

## What you need

The NEET score and rank, category, gender, domicile state and quota (all India or state). Ask for what is missing.

## Steps

1. Open https://mcc.nic.in/ and find the past round results PDFs for the all India quota. Read closing ranks per college and category for the last completed year.
2. For the state quota, open the state counselling site the user names, such as https://upneet.gov.in/ for Uttar Pradesh, and read its past allotment or cut-off PDF. Use only the official PDFs.
3. Compare the user's rank with the last allotted ranks and list colleges as likely, possible or reach. State the year and round used.
4. Remind the user to check fees and bond with the `in-neet-fee-bond-check` skill before choosing.
5. Say clearly that past data does not promise a seat.
6. If a page is down, ask the user to try again later and share the link. If the layout has changed or a figure is missing, say so and point to the linked official page instead of guessing. If a captcha or login appears, ask the user to complete it themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep roll numbers or admit card numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. Put the key fact first, then the next action. Give a short likely, possible and reach list first, then the data year.

## Sources

https://mcc.nic.in/
https://upneet.gov.in/
