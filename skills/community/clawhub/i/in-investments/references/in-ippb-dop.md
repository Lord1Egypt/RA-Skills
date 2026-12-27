---
name: in-ippb-dop
description: Check a Post Office savings account balance and statement and explain India Post banking (post office account, IPPB, DOP, balance, passbook).
homepage: https://ebanking.indiapost.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["rural"],
        "evidence": "https://indiapost.gov.in/banking-services/saving",
        "checked": "2026-12-19",
      },
  }
---

# India Post IPPB / Post Info status

## When to use

- "post office account balance"
- "Mere post office savings account me kitna paisa hai?"
- "Download my post office statement"

## What you need

The user's own login for India Post e-banking at https://ebanking.indiapost.gov.in/ , and a phone that can receive an OTP.
If the user has no login, ask them to register through the official page or visit the post office.

## Steps

1. Open https://ebanking.indiapost.gov.in/ in the OpenClaw browser on the user's own machine. There is no public API.
2. Ask the user to type their user ID and password themselves. Do not read or store them. If an OTP or captcha appears, ask the user to type it.
3. After login, open the account summary and read the balance, the account type and the last transactions the page shows.
4. If the user asks for a statement, open the statement page, choose the date range and read the entries; do not download unless asked.
5. If the login fails, the page is down or has changed, give the link and ask the user to try later or visit the post office. Do not retry more than twice.
6. Explain only what the screen shows; for interest rates on schemes, point to the India Post page in Sources.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show account numbers only as the last four digits. Do not store balances, user IDs or passwords.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the balance and the date. Then the last few transactions, then the next action.

## Sources

https://ebanking.indiapost.gov.in/
https://indiapost.gov.in/banking-services/saving
