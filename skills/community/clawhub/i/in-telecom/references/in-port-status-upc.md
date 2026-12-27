---
name: in-port-status-upc
description: Read a porting SMS and explain UPC validity, port status and why a port was rejected (UPC expired, port rejected, MNP status)
homepage: https://www.trai.gov.in
metadata:
  {
    "openclaw": { "emoji": "📨" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.indiatvnews.com/technology/news/jio-airtel-add-4-lakh-users-in-july-increase-in-number-portability-requests-across-the-country-trai-data-2025-08-30-1005878",
        "checked": "2026-12-19",
      },
  }
---

# Track porting status and UPC expiry

## When to use

- "port ho gaya?"
- "UPC reject kyu hua"
- The user sends a document, SMS or screenshot about this.

## What you need

The SMS the user received about the UPC or the port, or a screenshot of it.
The date the UPC was generated and the state of the number.

## Steps

1. Read the SMS or screenshot and pull out: UPC, date, validity, message about acceptance or rejection and the reason code or text.
2. Explain UPC validity: per the catalog, 4 days normally and 15 days in J&K and similar areas. The exact days by circle are in TRAI's MNP rules at https://www.trai.gov.in, so say to check that page.
3. If the UPC has expired, tell the user to generate a new one by SMS PORT <number> to 1900.
4. If the port was rejected, explain the reason in the SMS plainly (for example dues pending, wrong UPC, expired UPC, or KYC mismatch) and what to fix. If the reason is unclear, tell the user to ask the new operator.
5. If the SIM stops working during the port, tell the user to wait for the new operator's confirmation and not to restart the request.

## Privacy

Do not keep the UPC or number after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.trai.gov.in
