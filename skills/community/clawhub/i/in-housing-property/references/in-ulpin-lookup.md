---
name: in-ulpin-lookup
description: Find or explain a plot's 14-digit ULPIN (Bhu-Aadhaar) and what it is used for on state land record portals (ULPIN, Bhu-Aadhaar, land ID)
homepage: https://dolr.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["buyers", "landowners"],
        "evidence": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412",
        "checked": "2026-12-19",
      },
  }
---

# Find ULPIN (Bhu-Aadhaar)

## When to use

- "mere plot ka ULPIN kya hai"
- "What is ULPIN and how do I find mine?"
- "Bhu-Aadhaar number kaise nikalte hain"

## What you need

The state, district, village and the khasra, survey or khata number, and the user logged in on the state land records portal in the OpenClaw browser if the state requires it.

## Steps

1. Explain: ULPIN is a unique 14-digit ID for a land parcel under the Department of Land Resources scheme. See https://dolr.gov.in and the PIB note below.
2. Ask for the state and plot details. Lookup is on the state's own land record portal and varies by state; ask the user for the portal link or open the state link from the DoLR page. Do not guess a link.
3. Search with district, village and survey or khasra number. Read the ULPIN shown against the plot and the owner's name on the record.
4. If the record shows no ULPIN, say so; it may not be assigned yet in that state. Check the DoLR page and the local revenue office.
5. If a captcha or OTP appears, ask the user to complete it. If the portal is down or the layout changed, give the link and suggest trying later.
6. Read only; do not submit any request.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the user's portal password, in memory or files. Show only the last four digits back. Close the portal session when done.

## Reply

Reply in the user's language. First line: the ULPIN, or that none was found. Then plot details as shown and what it is used for.

## Sources

https://dolr.gov.in
https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412
