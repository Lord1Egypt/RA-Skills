---
name: in-loan-waiver-farmers
description: Check whether your name is on a state farm loan waiver (karj mafi) list on the state agriculture portal (loan waiver, karz mafi list)
homepage: https://agricoop.nic.in
metadata:
  {
    "openclaw": {
      "emoji": "🚜",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "credit-insurance",
      "access": "browser_login",
      "languages": [
        "hi"
      ],
      "users": [
        "farmers"
      ],
      "evidence": "https://agricoop.nic.in",
      "checked": "2026-12-19"
    }
  }
---

# State farm loan waiver status

## When to use

- "Karj mafi list me naam hai?"
- "Is my name in the state farm loan waiver list?"
- "Kisan karz mafi ka status dekho"

## What you need

The user's state, district, village, name as on land records, and the bank and loan account (last four digits).
Ask which waiver scheme the user means; each state has its own.

## Steps

1. Ask the user's state and scheme name. State portals differ and many have no open interface.
2. Look for the state's agriculture or waiver portal from the national site https://agricoop.nic.in. The catalog says that site was unreachable from the checker. If you cannot find the state portal, ask the user for the link from their bank or the state notice; do not guess.
3. Open the state's portal in the OpenClaw browser. Use the search for the beneficiary list by district, block, village or name. The user types any captcha or OTP.
4. Read the user's entry: name, bank, amount shown and status. If the name is not present, say so, and note that spelling differences are common; try the alternatives the user gives.
5. If the portal needs a login with an Aadhaar number, ask the user to type it.
6. If the name is not on the list but the user qualifies, tell the user to ask the bank branch or the local agriculture office; do not invent grievance numbers.
7. If the portal is down or changed, say so and ask the user to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, loan account, policy or card numbers in memory or files; show only the last four digits back.
Do not save passwords, OTPs or session cookies.

## Reply

Answer in the user's language.
First line: the key fact (status, amount, deadline or verdict).
Then the details in a short list, then the next action.
If you are unsure of a fact, say so and link the official page.

## Sources

https://agricoop.nic.in
