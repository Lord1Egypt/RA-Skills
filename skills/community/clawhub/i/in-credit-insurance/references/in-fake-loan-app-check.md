---
name: in-fake-loan-app-check
description: Check if a lending app or NBFC is RBI-registered before you borrow (fake loan app, instant loan app, NBFC list, RBI DLA)
homepage: https://www.rbi.org.in/Scripts/BS_NBFCList.aspx
metadata:
  {
    "openclaw": {
      "emoji": "🔍",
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
        "gig-workers",
        "low-income",
        "students"
      ],
      "evidence": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12382",
      "checked": "2026-12-19"
    }
  }
---

# Is this loan app legit

## When to use

- "Ye loan app sahi hai ya fraud?"
- "Is this instant loan app approved by RBI?"
- "Loan app wale dhamki de rahe hain"

## What you need

The app name, the lender name shown inside the app, and the company name from the Play Store or App Store listing.
Ask for a screenshot of the app's "About" or loan agreement page if the lender name is unclear.

## Steps

1. Open the RBI NBFC list at https://www.rbi.org.in/Scripts/BS_NBFCList.aspx in the OpenClaw browser. No login is needed.
2. Search the lender company name exactly as in the app's loan agreement. Note whether it appears on the list and its registered name.
3. Also check the RBI directory of digital lending apps on rbi.org.in. The exact page is not confirmed; if you cannot find it from the RBI site, say so and give the NBFC list result only.
4. Compare: the app name, the company in the agreement, and the NBFC listed. A mismatch, or an app that only names a partner NBFC, must be shown to the user.
5. Red flags to report if seen: the app asks for contacts, photos or gallery access, charges fees before disbursal, gives a very short repayment period, or the lender is not on the list.
6. If the site is down, or the list is a captcha page, ask the user to solve the captcha; do not bypass it. If the page layout changed, give the link and ask the user to search the name.
7. If the user is being harassed, point to the RBI Sachet and complaint links in Sources and to the national cybercrime reporting site only if the user asks; do not invent helpline numbers.
8. Tell the user: a listed lender is not a guarantee of fair terms; an unlisted one should not be used.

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

https://www.rbi.org.in/Scripts/BS_NBFCList.aspx
https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12382
https://sachet.rbi.org.in
