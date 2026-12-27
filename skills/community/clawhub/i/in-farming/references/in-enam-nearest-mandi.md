---
name: in-enam-nearest-mandi
description: List eNAM-integrated mandis near the user and the commodities traded (eNAM mandi list, nearest mandi, APMC).
homepage: https://enam.gov.in/web/
metadata:
  {
    "openclaw": { "emoji": "🏪" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2251543",
        "checked": "2026-12-19",
      },
  }
---

# Find eNAM mandi near me

## When to use

- "mere paas eNAM mandi kaun si hai"
- "Which eNAM mandis are in Nashik district?"
- "Is my local APMC on eNAM?"

## What you need

The state and district, and the commodity if the user wants one.

## Steps

1. Open https://enam.gov.in/web/ and find the list of integrated mandis. It is a static list; there is no documented API.
2. Filter by the user's state and district and read the mandi names and the commodities listed.
3. If the district has no mandi, list the nearest ones in the same state and say distances are not on the page; ask the user to check the route.
4. If the page is down, changed or the list does not load, say so and ask the user to send a screenshot or to check the linked page. Do not name mandis from memory.
5. Mention that registration on eNAM is a separate step; offer in-enam-register.

## Privacy

Keep nothing beyond the district and commodity, and only for this chat.

## Reply

Answer in the user's language. First line: the nearest eNAM mandis. Then commodities per mandi and the link to confirm.

## Sources

https://enam.gov.in/web/
https://pib.gov.in/PressReleasePage.aspx?PRID=2251543
