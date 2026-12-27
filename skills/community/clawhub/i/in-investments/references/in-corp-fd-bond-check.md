---
name: in-corp-fd-bond-check
description: Check the risk of a company FD, NBFC deposit or bond with credit ratings and the RBI NBFC list (company FD, NBFC, credit rating, 15% interest).
homepage: https://www.rbi.org.in/
metadata:
  {
    "openclaw": {
      "emoji": "📉",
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
        "elders"
      ],
      "evidence": "https://www.sebi.gov.in/investor.html",
      "checked": "2026-12-19"
    }
  }
---

# Check company FD and bond risk

## When to use

- "15% byaj wali FD safe hai?"
- "Is this NBFC fixed deposit safe?"
- "Is this bond rating good?"

## What you need

The company or issuer name, the promised interest, the tenure, and a brochure or application form if the user has it.

## Steps

1. Ask for the issuer name, interest rate and tenure. Read any brochure the user sends and note the rating, if one is printed.
2. Check the issuer on the RBI site https://www.rbi.org.in/ for the NBFC or HFC list, and whether the issuer is allowed to take public deposits. Read the wording on the page.
3. Find the rating on the websites of the rating agencies CRISIL, ICRA or CARE by searching the issuer name there. Note the rating, date and outlook. Open the agency sites by search; no direct link is given here.
4. Tell the user that company FDs are not covered by the bank deposit insurance. Check the DICGC page if unsure: https://www.dicgc.org.in/.
5. Explain that a rate far above bank FD rates means higher risk. List what you found and what you did not find.
6. Do not say the FD is safe or unsafe. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Lead with rating and RBI status found, or not found. Then the risk in plain words, then the next step.

## Sources

https://www.rbi.org.in/
https://www.sebi.gov.in/investor.html
