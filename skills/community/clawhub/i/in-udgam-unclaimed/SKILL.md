---
name: in-udgam-unclaimed
description: Search the RBI UDGAM portal for unclaimed bank deposits in old inactive accounts (UDGAM, unclaimed deposit, 10 year inactive account, RBI, dormant)
homepage: https://udgam.rbi.org.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families of deceased"],
        "evidence": "https://udgam.rbi.org.in",
        "checked": "2026-12-19",
      },
  }
---

# Find unclaimed bank deposits (UDGAM)

## When to use

- "purane account me paisa pada hai kya?"
- "Check if my late father has unclaimed deposits in any bank."
- "Find unclaimed money in my old savings account."

## What you need

The person's name and the mobile number the user can receive an OTP on, plus a PAN or other identifier the portal asks for.
For a deceased person the user must be the legal heir; tell them the portal's own claim steps apply.
Ask the user to be present for the OTP.

## Steps

1. Open https://udgam.rbi.org.in in the OpenClaw browser.
   The portal is JavaScript-rendered and has no public API, so use the browser, not web_fetch.
2. Choose to search for unclaimed deposits and select the bank or banks the user names.
3. Enter the fields the portal asks for, such as name, mobile number and an identifier.
   Read them from the user; do not guess.
4. When the portal asks for an OTP, stop and ask the user to type it themselves or send it in chat for this one use.
5. If a captcha appears, ask the user to solve it.
6. Read the result list: bank, account type and the masked account details the portal shows.
7. If nothing is found, say so, and say that only some banks and only deposits inactive for 10 years or more appear; the user can also check the bank directly.
8. If the portal is down, shows an error or has a changed layout, stop, say so and ask the user to try later or read the page text they see.
9. To claim a found deposit, tell the user to go to the bank concerned with KYC documents, and for a deceased holder with the death certificate and legal-heir proof; check the bank for exact papers.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep full account, PAN or Aadhaar numbers, or the OTP, in memory or files.
Show only the last four digits back.
Close the portal session after the search.

## Reply

Reply in the user's language, short.
First line: found or not found, and the bank names.
Then the next action, for example "Visit the branch with these documents".
If nothing is found, say the search is not final proof.

## Sources

https://udgam.rbi.org.in
