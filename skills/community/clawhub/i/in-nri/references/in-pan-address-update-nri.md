---
name: in-pan-address-update-nri
description: Guide a PAN correction to add a foreign address, passport number or NRI status through Protean (NSDL) or UTIITSL (PAN change, NRI PAN)
homepage: https://www.onlineservices.nsdl.com
metadata:
  {
    "openclaw": { "emoji": "📮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["nris"],
        "evidence": "https://www.onlineservices.nsdl.com",
        "checked": "2026-12-19",
      },
  }
---

# PAN card update for NRI address

## When to use

- "Update my PAN to US address"
- "PAN mein foreign address kaise daalun?"
- "NRI hone ke baad PAN details kaise badlein?"

## What you need

The PAN, the details to change (address, passport number, status), and proof documents. The user logs in and enters OTPs themselves.

## Steps

1. Ask what must change and read any proof document the user sends: overseas address proof, passport copy, and the old PAN card.
2. Open https://www.onlineservices.nsdl.com (Protean) in the OpenClaw browser, and choose the change or correction request for an existing PAN. This site did not respond in the last check; if it fails, ask the user to try later or use the other provider, UTIITSL, from its official site.
3. Help the user fill each field: name as on the passport, foreign address, country, and passport number if asked. Show a summary of every value before the user submits.
4. If a captcha or OTP appears, ask the user to enter it. If the page asks for a fee, tell the user the amount shown; the user pays.
5. Tell the user to keep the acknowledgement number and the page's next step, such as sending documents. The user does this.
6. If the page has changed, do not guess; give the link and ask the user to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the PAN, passport number or address after the chat; show only the last four digits.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://www.onlineservices.nsdl.com
