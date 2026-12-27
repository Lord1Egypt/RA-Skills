---
name: in-pan-fraud
description: Check for loans or income recorded under the user's PAN in AIS and credit reports and explain how to report misuse (PAN misuse, loan in my name, AIS, CIBIL).
homepage: https://eportal.incometax.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚨", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PAN misuse / loan in my name

## When to use

- "Mere PAN pe loan liya gaya hai"
- "पैन का गलत इस्तेमाल हुआ है, कैसे पता करें?"
- "Check if someone misused my PAN"

## What you need

The user's login on the income tax portal and on the credit bureau site, with OTPs typed by the user. The CIBIL site blocks bots, so the user may need to look at the page themselves.

## Steps

1. Open https://eportal.incometax.gov.in in the OpenClaw browser, sign in as the user (OTP typed by the user), and open the Annual Information Statement (AIS) or Form 26AS.
2. Read the entries and flag any income, tax deducted or transaction the user says they did not make. Quote only what the page shows.
3. Ask the user to open https://www.cibil.com, sign in and look at the credit report for loans or cards they do not recognise. Help read the report if the user sends it.
4. If something is wrong, point the user to the feedback option in AIS to dispute an entry, to the lender and the credit bureau's dispute process, and to the national cybercrime reporting site or local police. Check the official pages for the right link; do not invent one.
5. On a captcha, OTP, outage or changed page, tell the user and give the link.
6. You can report what you see; you cannot say who did it or give legal advice.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.
Do not keep the AIS or credit report contents after the task.

## Reply

Answer in the user's language, short, with the key fact first.
First line: 'nothing odd seen' or the entries that look wrong. Then the reporting steps.

## Sources

https://www.incometax.gov.in
https://eportal.incometax.gov.in
https://www.cibil.com
