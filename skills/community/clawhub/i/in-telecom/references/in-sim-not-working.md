---
name: in-sim-not-working
description: Triage a SIM not working: no signal, SIM not registered, emergency calls only (SIM not working, network nahi aa raha, no service)
homepage: https://www.trai.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔧" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984",
        "checked": "2026-12-19",
      },
  }
---

# SIM not working diagnosis

## When to use

- "SIM not registered"
- "network nahi aa raha"
- The user sends a document, SMS or screenshot about this.

## What you need

The phone model, the operator, the exact message on screen (No service, SIM not registered, Emergency calls only), and when it began.
Whether it happens at home or everywhere.

## Steps

1. Ask for the message and whether another SIM works in the same phone.
2. Quick checks: restart the phone, toggle airplane mode on and off, take out and refit the SIM, set network mode to automatic, and try the SIM in another phone.
3. If it fails in every phone, the SIM may be deactivated, damaged or blocked. Tell the user to check with the operator through its official app or care number.
4. If service stopped suddenly and money moved from the bank, see `in-sim-swap-fraud` at once.
5. If the problem is only in one area, see `in-no-network-complaint`.
6. If the SIM was inactive for long, see `in-keep-sim-active`.
7. If a message is shown that you cannot match, ask the user to send a screenshot.

## Privacy

Do not keep the IMEI or phone number after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.trai.gov.in
