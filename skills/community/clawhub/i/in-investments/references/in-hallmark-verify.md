---
name: in-hallmark-verify
description: Verify the HUID hallmark of gold jewellery on BIS Care (hallmark check, HUID, BIS, gehne ka HUID, purity).
homepage: https://www.bis.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers", "women"],
        "evidence": "https://www.bis.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Verify hallmark (HUID)

## When to use

- "gehne ka HUID check karo"
- "Is this hallmark and HUID genuine on my gold chain?"
- "Mere gold ke gehne ki purity kaise check karun?"

## What you need

The 6-character HUID printed on the jewellery, and a photo of the hallmark if the user can send one.
The mark should show the BIS logo, the purity grade and the HUID.

## Steps

1. Read the photo or the text and note the BIS logo, the purity (such as 22K916) and the HUID.
2. Open https://www.bis.gov.in/ in the OpenClaw browser and look for the HUID verification under the hallmarking section. The verification is on the BIS Care app; whether a web page exists is not confirmed. If no web page is found, tell the user to install the official BIS Care app from their phone's store and use the verify HUID option there.
3. If a web form is found, enter the HUID in its field. If it asks for a captcha or OTP, ask the user to type it themselves.
4. Compare what the page or app returns (jeweller, article type, purity, weight) with the piece and the bill. Say if anything differs.
5. If the HUID is not found or the details do not match, say so and suggest asking the jeweller, and complaining through the BIS site; read the complaint route from the official page rather than guessing it.
6. If the site is down or the page has changed, give the link and say to retry.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the bill, jeweller name or the user's address after the chat.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: HUID matched or not matched, and the purity it shows. Then what to check on the piece and the next action.

## Sources

https://www.bis.gov.in/
