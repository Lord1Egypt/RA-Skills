---
name: in-fastag-balance
description: Check FASTag balance on the issuing bank's portal and guide a UPI top-up (FASTag balance, recharge, low balance, ICICI, HDFC, Paytm).
homepage: https://fastag.ihmcl.com
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["car-owners", "truckers"],
        "evidence": "https://fastag.ihmcl.com",
        "checked": "2026-12-19",
      },
  }
---

# FASTag balance and recharge

## When to use

- "FASTag balance"
- "FASTag recharge karo"
- ""Is my FASTag balance enough for the toll tomorrow?""

## What you need

The FASTag issuer bank (printed on the tag or in the SMS) and the vehicle number or tag ID. The user must be logged in to that bank's FASTag portal or app in the OpenClaw browser.

## Steps

1. Ask which bank issued the tag. There is no single open API for balances, so use that bank's FASTag page; https://fastag.ihmcl.com lists issuer information.
2. Open the issuer's login page in the user's browser. Ask the user to log in; do not type their password.
3. Read the wallet balance, tag status (active, low balance, blacklisted) and the last few toll entries.
4. If the user wants to top up, open the recharge page, enter the amount the user gave and choose UPI. Stop at the confirmation screen.
5. The user approves the UPI request in their own UPI app. Never enter a UPI PIN.
6. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
7. If the tag shows blacklisted or KYV pending, switch to `in-fastag-kyv`.
8. If the page is down or has changed, say so, do not guess, and give the official link for the user to open.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the wallet login, tag ID or UPI ID. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: balance and tag status. Then the top-up outcome or the next action.

## Sources

https://fastag.ihmcl.com
