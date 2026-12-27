---
name: in-track-order-from-message
description: Read a forwarded order or shipping SMS or email, find the AWB and courier, and say where the parcel is (Amazon, Flipkart, Delhivery, order kahan hai).
homepage: https://www.delhivery.com/tracking
metadata:
  {
    "openclaw": { "emoji": "📦" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "urban-shoppers"],
        "evidence": "https://inc42.com/buzz/5-1-lakh-complaints-filed-against-ecommerce-platforms-in-2025-govt/",
        "checked": "2026-12-19",
      },
  }
---

# Track an order from an SMS or email

## When to use

- "Mera Amazon ka order kahan hai?" (with the SMS forwarded)
- "Where is my Flipkart parcel?"
- The user forwards a shipping SMS, email or screenshot and asks for status.

## What you need

The forwarded SMS, email or screenshot of the shipping message.
If there is no AWB in it, ask the user for the order page screenshot.

## Steps

1. Read the message and pull out: platform, product, order date, courier name, AWB or tracking number, expected delivery date and any tracking link.
2. If the message has a tracking link, tell the user to open it, or open it yourself with `web_fetch`. Never open a link that is not on a known courier or marketplace domain; warn if it looks like a phishing link.
3. Otherwise use the courier's public tracking page: Delhivery https://www.delhivery.com/tracking or Blue Dart https://www.bluedart.com/tracking. For Ecom Express or Xpressbees, ask for the link in the message; do not guess a URL.
4. There is no open API without an account. If a page needs a captcha, ask the user to type it; if it is down or changed, say so and give the link.
5. Read the scans newest first and explain in plain words: shipped, in transit, out for delivery, attempted, delivered.
6. If the expected date has passed, say so and suggest contacting the seller through the platform's order page.
7. If the message asks for money, an OTP or a "delivery fee" link, warn that it may be a scam; real couriers do not ask for the OTP to be shared by chat. For fraud, https://cybercrime.gov.in/ is the official portal.

## Privacy

Do not keep the delivery address, phone or OTP seen in the message. Keep only the AWB and courier if the user wants later checks.

## Reply

Answer in the user's language.
First line: where the parcel is and the expected date.
Then the last scans in plain words.
End with the next action.

## Sources

https://www.delhivery.com/tracking
https://www.bluedart.com/tracking
https://cybercrime.gov.in/
