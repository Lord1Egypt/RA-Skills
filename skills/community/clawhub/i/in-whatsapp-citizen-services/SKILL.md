---
name: in-whatsapp-citizen-services
description: Find and use the official MyGov Helpdesk WhatsApp bot and state bots for certificates and complaints (MyGov Helpdesk, DigiLocker on WhatsApp, 9013151515).
homepage: https://www.mygov.in/
metadata:
  {
    "openclaw": { "emoji": "💬", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.mygov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Use official WhatsApp governance bots

## When to use

- "WhatsApp pe DigiLocker kaise use karun?"
- "MyGov Helpdesk ka number kya hai?"
- "Is there a WhatsApp bot for my state's certificates?"

## What you need

What the user wants (a certificate, a document, a complaint), their state, and WhatsApp on their own phone.

## Steps

1. Open https://www.mygov.in/ in the OpenClaw browser and confirm the MyGov Helpdesk WhatsApp number. The number listed for this pack is 9013151515; if the page shows a different number, use the page.
2. Tell the user to save the number and send "Hi" from their own WhatsApp. You cannot send messages from the user's WhatsApp.
3. Walk through the menu the bot shows: pick the service (for example DigiLocker), then follow its prompts. The user types any OTP or Aadhaar-linked detail themselves.
4. For a state bot, search the state government portal linked from https://www.mygov.in/ and give the number only if the official page shows it.
5. If the page is down or changed, give the link and say to check it for the current number.
6. Warn about fake bots: the official bot never asks for money, a UPI PIN or a card number.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.
Do not keep documents the bot returns beyond this chat.

## Reply

Answer in the user's language.
First line: the official number and the service it offers.
Then the steps to start, in two or three short lines.

## Sources

https://www.mygov.in/
