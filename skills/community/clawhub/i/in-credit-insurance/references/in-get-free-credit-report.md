---
name: in-get-free-credit-report
description: Guide you to claim your free credit report from CIBIL, Experian, Equifax and CRIF High Mark (free CIBIL report, credit score, annual report)
homepage: https://www.cibil.com
metadata:
  {
    "openclaw": {
      "emoji": "📄",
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
        "salaried",
        "self-employed"
      ],
      "evidence": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12553",
      "checked": "2026-12-19"
    }
  }
---

# Get my free credit report

## When to use

- "Free CIBIL report kaise nikale?"
- "How do I get my free annual credit report from all four bureaus?"
- "Experian aur CRIF ki report kaise milegi?"

## What you need

The user's own login on each bureau site, mobile number for OTP, and their PAN typed by the user.
Ask which bureaus they want. There are four: CIBIL, Experian, Equifax and CRIF High Mark.

## Steps

1. Tell the user that RBI circular RBI/2023-24/73 gives a free full credit report from each credit information company. The frequency is not confirmed on the RBI page; ask the user to check the bureau page for the current rule.
2. Open the bureau site in the OpenClaw browser: https://www.cibil.com, https://www.experian.in, https://www.equifax.co.in or https://www.crifhighmark.com. cibil.com may block automated access; if so, ask the user to open it on their own browser.
3. Go to the page for the free or annual credit report on that site. If you cannot find it, tell the user to look for it in the site menu; do not guess a link.
4. The user enters name, PAN, date of birth and mobile number. Do not type PAN or Aadhaar yourself; ask the user to type them.
5. On OTP or captcha, stop and ask the user to enter it. Do not retry more than once.
6. After the report shows, ask the user to download it as PDF. Do not send the PDF anywhere.
7. If the site is down or the layout changed, say so, give the link and suggest trying later.
8. Offer `in-explain-cibil-report` to read the report.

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

https://www.cibil.com
https://www.experian.in
https://www.equifax.co.in
https://www.crifhighmark.com
https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12553
