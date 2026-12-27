---
name: in-po-rates-quarter
description: Tell the current quarter interest rates of post office small savings schemes and whether they changed (small savings rates, PPF, SSY, NSC, SCSS).
homepage: https://www.nsiindia.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "rural"],
        "evidence": "https://indiapost.gov.in/banking-services/saving",
        "checked": "2026-12-19",
      },
  }
---

# Small savings rates this quarter

## When to use

- "is quarter ka byaj dar"
- "What is the PPF rate this quarter?"
- "Sukanya aur SCSS ka byaj kitna hai abhi?"

## What you need

Which schemes the user cares about. If none is named, list all schemes shown on the page.

## Steps

1. Open https://indiapost.gov.in/banking-services/saving in the OpenClaw browser and read the rate table with the quarter it names.
2. Also try https://www.nsiindia.gov.in/ for the Finance Ministry notice. That site had a TLS certificate error on 2026-12-19; if the browser warns, do not click through, and say it could not be verified.
3. Report each scheme's rate and the quarter exactly as written. If you cannot find the previous quarter's rate on a page, say change is unknown instead of guessing.
4. If both pages are down or the layout has changed, say so and ask the user to check the linked page or the latest Finance Ministry notice.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Nothing personal is needed; do not keep anything.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: the rate asked for and its quarter. Then a short list of the other schemes and any change you could confirm.

## Sources

https://indiapost.gov.in/banking-services/saving
https://www.nsiindia.gov.in/
