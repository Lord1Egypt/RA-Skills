---
name: in-coop-bank-safety
description: Check whether a small bank or co-operative bank is under RBI restrictions and how deposit insurance applies (co-op bank, DICGC, RBI directions).
homepage: https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx
metadata:
  {
    "openclaw": {
      "emoji": "🏪",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "rural",
        "shopkeepers"
      ],
      "evidence": "https://www.dicgc.org.in/",
      "checked": "2026-12-19"
    }
  }
---

# Is my small bank safe

## When to use

- "society bank me paisa safe hai?"
- "Mere co-operative bank par RBI ki pabandi to nahi?"
- "Is my urban co-operative bank under RBI restrictions?"

## What you need

The bank's full name and city, and the total deposited in that bank by the user.

## Steps

1. Ask the bank's full name, city and the user's total deposits in it.
2. Open https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx and look through recent press releases for the bank's name, such as directions, restrictions or licence action. Also search https://www.rbi.org.in/ for the bank.
3. Open https://www.dicgc.org.in/ and read the current insurance cover and rules. The cover is per depositor per bank; read the exact terms from the page.
4. Tell the user what you found: any action, or none found. A missing release does not prove the bank is safe.
5. If deposits are above the insured limit, offer to use the `in-fd-ladder` skill.
6. On captcha, ask the user to type it. If the page is down or has changed, give the link and say to check by hand. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Lead with: action found, or none found on the pages checked. Then the insurance rule, then the next step.

## Sources

https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx
https://www.dicgc.org.in/
