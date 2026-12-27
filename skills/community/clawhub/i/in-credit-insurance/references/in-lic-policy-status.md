---
name: in-lic-policy-status
description: Check LIC policy status, premium due date, loan value and surrender value on the LIC customer portal (LIC policy, premium due, ebiz)
homepage: https://ebiz.licindia.in/D2CPM
metadata:
  {
    "openclaw": {
      "emoji": "🏦",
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
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "rural",
        "salaried"
      ],
      "evidence": "https://licindia.in",
      "checked": "2026-12-19"
    }
  }
---

# LIC policy status and premium due

## When to use

- "Meri LIC policy ka status batao"
- "When is my LIC premium due?"
- "LIC loan kitna mil sakta hai?"

## What you need

The user's LIC customer portal login (user registered). The user types the password.
If not registered, the user registers; ask for the policy number to be typed on the page.

## Steps

1. Open https://ebiz.licindia.in/D2CPM in the OpenClaw browser. The page loads via JavaScript, so wait for it. The catalog says the checker could not read it; do not assume field names.
2. Ask the user to log in with their own user ID and password. If a captcha or OTP appears, the user types it.
3. After login, find the policy list and open the policy. Read: plan, status (in force, lapsed, paid-up), premium amount, next due date, last paid date.
4. If the portal shows loan value or surrender value, read it and say it is as shown on the page at that time.
5. If the policy is lapsed, offer `in-lic-lapsed-revival`.
6. If the portal is down, the user is locked out or the layout changed, say so and give the link. Tell the user to ask a branch for help.
7. Do not pay any premium. Premium payment needs the user's own action in the portal.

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

https://ebiz.licindia.in/D2CPM
https://licindia.in
