---
name: in-pest-advisory
description: Share current pest and disease alerts for your crop and district from ICAR, NCIPM and KVK pages (kapas gulabi sundi, kisan advisory, pest alert).
homepage: https://ncipm.icar.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🐛" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi", "mr", "gu", "te"],
        "users": ["farmers"],
        "evidence": "https://www.icar.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# Local pest advisory

## When to use

- "kapas mein gulabi sundi aayi kya"
- "Any pest alert for paddy in my district?"
- "Meri fasal mein keede ki salah chahiye"

## What you need

The crop, the stage (sowing, flowering, harvest), the district and state, and what the user saw if anything.

## Steps

1. Open https://ncipm.icar.gov.in/ with web_fetch and look for current pest surveillance or advisory pages for the crop. Then check the Krishi Vigyan Kendra page at https://kvk.icar.gov.in for the user's district, and the state agriculture university site.
2. Read the advisory: the pest, the signs, the threshold, and the control steps. Quote what the page says and its date.
3. If the advisory is old (before the current season) or the district is not covered, say so; do not present it as a live alert.
4. For chemical control, name only what the advisory names and tell the user to read the label and buy only registered products. Use `in-pesticide-safety-check` for a product check.
5. Send the user to the Kisan Call Centre or the nearest KVK if signs are severe or unclear. Do not state a helpline number you have not confirmed on an official page.
6. If a page is down, say so and link it.

## Privacy

Do not keep the user's location after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say if there is a current alert for the crop and district, then the signs to look for and the first action.
Answer in the user's language.

## Sources

https://ncipm.icar.gov.in/
https://kvk.icar.gov.in
https://www.icar.org.in/
