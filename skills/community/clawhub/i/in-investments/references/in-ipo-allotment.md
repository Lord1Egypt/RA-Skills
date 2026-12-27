---
name: in-ipo-allotment
description: Check IPO allotment status on the registrar's page with PAN or application number (IPO allotment, allot hua, KFintech, MUFG Intime, Bigshare).
homepage: https://in.mpms.mufg.com/Initial_Offer/public-issues.html
metadata:
  {
    "openclaw": { "emoji": "🎟️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["investors"],
        "evidence": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
        "checked": "2026-12-19",
      },
  }
---

# Check IPO allotment status

## When to use

- "IPO allot hua kya"
- "Check allotment for my IPO using PAN"
- "Mera IPO allotment status batao"

## What you need

The IPO name, the registrar (shown in the offer document or the broker app) and the user's PAN, application number or demat ID.
If the registrar is unknown, ask the user or try the pages in Sources.

## Steps

1. Open the registrar's page: https://in.mpms.mufg.com/Initial_Offer/public-issues.html , https://ipostatus.kfintech.com/ or https://www.bigshareonline.com/ipo_Status.html .
2. Select the IPO name from the dropdown, choose the search type (PAN, application number or DP/client ID) and enter what the user gives you. Do not enter more than the form asks.
3. The form has a captcha. Ask the user to solve or type it. Do not try to bypass it.
4. Read the result: shares applied, shares allotted and status. If it says not allotted, say that the bid amount is released as the ASBA or UPI process returns; the user checks their bank or UPI app.
5. If the IPO is not in the list yet, say that the registrar updates it after the basis of allotment is finalised, and try again later.
6. If the page is down or has changed, give the link and try another registrar page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the PAN or application number. Show the last four digits of PAN only.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: allotted or not allotted, and the number of shares. Then the listing or refund next step.

## Sources

https://in.mpms.mufg.com/Initial_Offer/public-issues.html
https://ipostatus.kfintech.com/
https://www.bigshareonline.com/ipo_Status.html
https://www.nseindia.com/market-data/all-upcoming-issues-ipo
