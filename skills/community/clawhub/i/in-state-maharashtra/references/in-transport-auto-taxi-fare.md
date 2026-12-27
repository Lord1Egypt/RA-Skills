---
name: in-transport-auto-taxi-fare
description: Work out an official Maharashtra auto or taxi meter fare from the published fare chart and explain rider rights (Mumbai auto fare, taxi fare, meter, RTO fare).
homepage: https://parivahan.gov.in/parivahan
metadata:
  {
    "openclaw": {
      "emoji": "🛺"
    },
    "india": {
      "area": "state-maharashtra",
      "access": "document",
      "languages": [
        "mr",
        "hi",
        "en"
      ],
      "users": [
        "commuters"
      ],
      "evidence": "https://transport.maharashtra.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Auto and taxi meter fare and rights

## When to use

- "Dadar te Bandra auto bhade kiti?"
- "Auto wala meter se nahi chal raha, kya karun?"
- The user sends a photo of a fare card or a meter reading.

## What you need

The pickup and drop places, the time of day, the vehicle type, and the fare chart, RTO notice or meter photo if the user has one.

## Steps

1. Ask for the pickup, drop and vehicle type, and for any fare chart or notice the user has.
2. The Maharashtra transport site https://transport.maharashtra.gov.in returned an HTTP 500 error on 2026-12-19. Try it with web_fetch for the current fare notice; if it fails, say so.
3. Compute a fare only from a published official chart or notice. Show the rates and the arithmetic. Never invent a rate, a night charge or a distance.
4. If no official chart is available, say you cannot give an official fare, give the transport department link and suggest the user ask the RTO.
5. If the user reports overcharging or a refusal, explain that the official channel is the transport department or RTO and link the page; do not quote a helpline number you have not read on the official page.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep the documents the user sends after the answer; keep only a reference number or date if the user agrees to a reminder.

## Reply

Reply in the user's language, short, with the key fact first (status, amount, due date or answer), then the next action.
If the official page could not be read or does not say something, state that and link it; do not fill the gap.

## Sources

https://transport.maharashtra.gov.in
https://parivahan.gov.in/parivahan
