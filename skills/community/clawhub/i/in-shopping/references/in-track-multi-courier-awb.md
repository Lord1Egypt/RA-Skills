---
name: in-track-multi-courier-awb
description: Guess the courier from an AWB number and check status on Delhivery, DTDC, Blue Dart, Ecom or Xpressbees (AWB tracking, courier kaun si, consignment).
homepage: https://www.delhivery.com/tracking
metadata:
  {
    "openclaw": { "emoji": "🚚" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["shoppers", "small-sellers"],
        "evidence": "https://inc42.com/buzz/5-1-lakh-complaints-filed-against-ecommerce-platforms-in-2025-govt/",
        "checked": "2026-12-19",
      },
  }
---

# Track any courier AWB number

## When to use

- "DTDC tracking 7X1234567"
- "AWB 12345678901 kaun si courier hai?"
- "Track this AWB for me"

## What you need

The AWB or consignment number, and the sender or shop name if the user knows it.
Ask for any courier name seen on the parcel, box or SMS.

## Steps

1. Take the AWB from the user. Ask where it came from: the SMS or label often names the courier.
2. If the courier is named, use its own page. Delhivery https://www.delhivery.com/tracking or Blue Dart https://www.bluedart.com/tracking. For DTDC, Ecom Express, Xpressbees or Shadowfax, ask the user for the tracking link in the message, or find the courier's official site; do not guess a URL.
3. If the courier is not named, do not claim a certain match from the number alone. Number formats overlap. Offer the most likely courier as a guess, and try the tracking pages in turn only with the user's agreement.
4. Open the tracking page with `web_fetch` or the browser. If it asks for a captcha, ask the user to type it. If the page needs JavaScript, is down or has changed, say so and give the link.
5. Aggregators like 17TRACK https://www.17track.net/en/api and Ship24 https://www.ship24.com need an API key meant for businesses; mention them only if the user has a key.
6. Read the scans newest first and explain each in plain words.
7. If no courier shows the number, suggest asking the seller for the right courier and number.

## Privacy

Do not keep the receiver's name, address or phone. Keep the AWB only if the user wants later checks.

## Reply

Answer in the user's language.
First line: courier (certain or guessed) and current status.
Then the last scans in plain words.
End with the next action.

## Sources

https://www.delhivery.com/tracking
https://www.bluedart.com/tracking
https://www.17track.net/en/api
https://www.ship24.com
