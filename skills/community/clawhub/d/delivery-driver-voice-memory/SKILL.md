---
name: delivery-driver-voice-memory
description: Turn post-delivery voice dictations into remembered per-stop delivery intelligence. What it does: transcribes the driver's 10-second dictation at the door — gate codes, hide spots, customer instructions, exceptions, photos taken — and remembers every stop's history so access notes and customer preferences are recallable before the next route. Who pays and why: last-mile fleets, dispatchers, and delivery operations pay because failed deliveries cost $15-40 each in redelivery, "it wasn't at the door" disputes get settled with a timestamped voice record, and access knowledge currently lives in the driver's head or a lost paper note. Pilot price: $199 one-time for a 14-day pilot covering a 5-vehicle fleet's live routes. Use when an agent records a post-delivery voice note, needs a customer's access instructions before the next stop, or is resolving a delivery dispute from a remembered timestamped record. Requires a BlueColumn API key (bc_live_*).
---

# Delivery Driver Voice Memory — BlueColumn Skill

The best delivery knowledge lives in the driver's head: the gate code that changed, the dog in the side yard, the customer who said "call me when you're outside." This skill turns a 10-second dictation at the door into a remembered record — access notes, hide spots, exceptions, and customer preferences — so the next driver, the next route, and the next dispute all run on what was actually said, not on a lost paper note.

## Setup

Get a free key at https://bluecolumn.ai/login (no card). Keys look like `bc_live_*`. Base URL: `https://api.bluecolumn.ai`. Endpoints used: `/remember`, `/recall`, `/note`.

## Capture the stop right after delivery

Dictate at the door. Send the audio, or store the dictated summary. BlueColumn transcribes and indexes the stop.

```bash
curl -X POST https://api.bluecolumn.ai/remember \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "audio_url": "https://example.com/deliveries/8820-n-19th-ave-2026-12-03.mp3",
    "text": "DELIVERY — 8820 N 19th Ave, Phoenix, 2026-12-03 14:22. Customer Maria. Gate code 4471 (changed from 4412 — new code confirmed by phone). Dog in side yard: do not knock, ring the bell only. Package hidden behind the blue gas meter, not on the porch. Customer asked to call on arrival. Porch photo taken for proof.",
    "title": "delivery - 8820 N 19th Ave - Maria - 2026-12-03"
  }'
```

## Recall access notes before the next stop

Before the next route — or when a substitute driver covers the territory — pull the remembered access knowledge so nobody redials the gate company or gets the dog story secondhand.

```bash
curl -X POST https://api.bluecolumn.ai/recall \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"q": "What are the access instructions, gate codes, and dog warnings for 8820 N 19th Ave, and has this customer had any prior exceptions?"}'
```

## Log the exception

Refused delivery, no access, damaged package, wrong address — note it with tags so redeliveries and disputes have a timestamped trail.

```bash
curl -X POST https://api.bluecolumn.ai/note \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "8820 N 19th Ave: refused delivery 2026-12-03 — customer wanted evening window, rescheduled to 12/04 17:00-19:00. Gate code 4471 still valid. Call on arrival per standing instruction.", "tags": ["delivery", "exception", "redelivery", "8820-n-19th-ave", "maria"]}'
```

## Workflow

1. **At the door** — driver dictates 10-20 seconds: access notes, gate codes, hide spots, customer requests, photo confirmation.
2. **Before the next route** — recall per-stop access knowledge; substitute drivers get the same memory as the regular driver.
3. **On exception** — note the refusal, no-access, or damage with tags so redelivery windows and proof are one recall away.
4. **On dispute** — recall the timestamped record: what the customer asked for, when the driver arrived, where the package was placed, and that the porch photo exists.

## Billing

If the API returns `402` or `429`, read `topup_url` / `upgrade_url` from the error body and surface that link to the user — do not retry.
