---
name: in-welfare-mjpjay
description: Find an empanelled hospital and check cover under Maharashtra's Mahatma Phule Jan Arogya Yojana (MJPJAY, Jan Arogya, Rs 5 lakh cover, PMJAY).
homepage: https://www.jeevandayee.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏥",
    "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["households"],
        "evidence": "https://www.jeevandayee.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Jan Arogya Yojana hospital finder

## When to use

- "jan arogya yojana hospital"
- "Mere shehar mein MJPJAY ka hospital kahan hai?"
- "Am I eligible for the Rs 5 lakh health cover?"

## What you need

The district or city and the treatment needed.
The ration card or health card details only if the user wants to check eligibility, and the user's own login if the portal needs one.

## Steps

1. Open https://www.jeevandayee.gov.in in the OpenClaw browser.
   The scheme has been merged with PMJAY and this address may have changed or time out. If so, tell the user and ask them to check the scheme pages linked from the official Maharashtra health department site.
2. Look for the empanelled hospital list or the hospital search. Choose the district and, if offered, the specialty or treatment.
3. Read for each hospital: name, address, and listed specialties.
4. For eligibility, read what the page says about the Rs 5 lakh cover and who qualifies. Tell the user what documents it asks for, such as a ration card. Do not decide eligibility yourself.
5. If a login, OTP or captcha appears, ask the user to complete it themselves.
6. Say that the hospital must confirm the cover before admission, and to ask its Arogyamitra desk or the official helpline on the portal.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's health details, Aadhaar or ration card numbers. Show only the last four digits back.

## Reply

Reply in the user's language.
First line: the nearest empanelled hospitals found, or that the portal could not be reached. Then eligibility notes and the next action.

## Sources

https://www.jeevandayee.gov.in
