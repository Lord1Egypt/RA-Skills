---
name: in-port-out-mnp
description: Guide the user to port a mobile number (MNP) by SMS PORT to 1900, get a UPC and switch operator (port, MNP, UPC, Jio Airtel Vi BSNL)
homepage: https://www.trai.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔁" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone", "salaried"],
        "evidence": "https://www.indiatvnews.com/technology/news/jio-airtel-add-4-lakh-users-in-july-increase-in-number-portability-requests-across-the-country-trai-data-2025-08-30-1005878",
        "checked": "2026-12-19",
      },
  }
---

# Port my number (MNP)

## When to use

- "number port karna hai Jio se Airtel"
- "how to port number"
- The user sends a document, SMS or screenshot about this.

## What you need

The number to port, the current operator, and the wish operator.
Whether any bill or dues are pending (postpaid).

## Steps

1. Tell the user to check the new operator's plans first; for a price comparison use `in-recharge-best-plan`.
2. To get the Unique Porting Code (UPC), the user sends an SMS from the number to be ported: PORT followed by the 10-digit number, to 1900. Example format: PORT 9XXXXXXXXX. The user sends it; you do not.
3. Tell the user to pick the new operator and give the UPC at its store or in its app. The new operator asks for KYC and completes the request.
4. Say that postpaid dues, a recent SIM change or a pending request can cause rejection. For the UPC validity and timeline, use `in-port-status-upc`.
5. Tell the user not to share the UPC with anyone except the new operator.
6. For current MNP rules, point to TRAI at https://www.trai.gov.in and say to check it.

## Privacy

Do not keep the number or the UPC after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.trai.gov.in
