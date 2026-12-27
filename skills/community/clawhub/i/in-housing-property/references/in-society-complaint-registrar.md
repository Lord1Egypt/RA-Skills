---
name: in-society-complaint-registrar
description: Draft and route a complaint against a housing society committee to the registrar or society court (cooperative society, registrar, committee)
homepage: https://sahakar.maharashtra.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏢", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "hi", "mr"],
        "users": ["flat owners"],
        "evidence": "https://sahakar.maharashtra.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Complaint to cooperative registrar

## When to use

- "committee paise ka hisaab nahi de rahi"
- "How do I complain against my society committee?"
- "Society ke khilaf registrar ko shikayat likhni hai"

## What you need

The state, the society's registration number and name, the user's flat and share details, the issue with dates, proof such as notices and receipts, and a record of earlier written requests. The user must be logged in on the state portal if one is used.

## Steps

1. Ask for the state. Cooperative society law and the complaint route are state matters. For Maharashtra see https://sahakar.maharashtra.gov.in; for others ask for the state cooperative department site.
2. Read the user's documents and write a dated list of facts. Separate what is proved by a document from what the user says.
3. Say which authority likely handles it, such as the Registrar or the cooperative court, only as read from the official site. If unclear, say to check the site or ask the Registrar's office.
4. Draft the complaint: society details, the grievance, the relief wanted, and the list of attachments.
5. If the state portal has a complaint form, open it in the user's logged-in browser and fill it from the draft. There is no API. Stop at any field you cannot fill from the user's documents and ask.
6. If a captcha or OTP appears, ask the user to complete it. If the portal is down or has changed, give the draft as text and the office address from the official page.
7. Show the full form and attachments and wait for a yes before submitting. Read back the acknowledgement number.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the user's portal password, in memory or files. Show only the last four digits back. Close the portal session when done.

## Reply

Reply in the user's language. First line: whether the complaint was drafted or filed. Then the acknowledgement number or the missing items.

## Sources

https://sahakar.maharashtra.gov.in
