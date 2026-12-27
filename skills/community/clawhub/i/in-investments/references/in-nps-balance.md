---
name: in-nps-balance
description: Check NPS balance and statement and explain fund mix and returns from the CRA site or statement PDF (NPS balance, PRAN, CRA, NPS statement, NPS me kitna hai).
homepage: https://cra-nsdl.com/CRA/
metadata:
  {
    "openclaw": { "emoji": "🏛️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["government", "salaried"],
        "evidence": "https://www.pfrda.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# NPS statement and balance

## When to use

- "NPS me kitna hai"
- "Explain my NPS statement"
- "NPS ka fund mix aur returns samjhao"

## What you need

The user's PRAN and login on a CRA site, or the statement PDF. The user types any password, OTP or captcha.
If the user already has the statement, read it instead of logging in.

## Steps

1. If the user sends a statement, read it and skip to step 5.
2. Otherwise open the CRA site the user's account is with: https://cra-nsdl.com/CRA/ (it did not load when checked) or https://npscra.proteantech.in/ . Ask the user to enter the PRAN, password and OTP or captcha themselves.
3. After login, open the transaction statement or the holding statement and select the period.
4. Read the total value, contributions made, the units in each scheme, the NAV, and the asset mix (equity, corporate bonds, government securities, alternate).
5. Explain in plain words: contributions, current value, and the gain over the contribution amount. Compare the fund mix with the choice the user made, such as active or auto.
6. If a site is down or changed, give the link and ask the user to download the statement and send it.
7. For rules on withdrawals and returns, see the PFRDA page in Sources; do not quote them from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show the PRAN only as the last four digits. Do not store passwords, balances or statements.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the total NPS value and the date. Then the fund mix, the contributions and the gain, and the next action.

## Sources

https://cra-nsdl.com/CRA/
https://npscra.proteantech.in/
https://www.pfrda.org.in/
