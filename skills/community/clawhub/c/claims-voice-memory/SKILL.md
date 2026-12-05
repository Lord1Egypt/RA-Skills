---
name: claims-voice-memory
description: Turn first-notice-of-loss calls into structured claim files. What it does: transcribes the policyholder's claim call or voicemail, extracts date of loss, location, injuries, property damage, witnesses, and promised photos, remembers every prior claim on the same claimant, policy, vehicle, or address, and drafts the adjuster's first checklist. Who pays and why: P&C carriers, MGAs, and third-party claims administrators pay because FNOL accuracy sets the reserve and the fraud signal, and adjusters who re-ask what the caller already said lose the claimant's confidence. Pilot price: $499 one-time for a 14-day FNOL pilot on your real claims line. Use when an agent takes first-notice-of-loss calls or voicemails for property and casualty claims. Requires a BlueColumn API key (bc_live_*).
---

# Claims Voice Memory — BlueColumn Skill

The first call after a loss sets the reserve, the fraud signal, and the claimant's opinion of the carrier. This skill turns that call into a structured claim file, pulls every prior claim on the same claimant, vehicle, or address before an adjuster is assigned, and logs each follow-up — so FNOL is captured once, recalled forever, and never re-asked.

## Setup

Get a free key at https://bluecolumn.ai/login (no card). Keys look like `bc_live_*`. Base URL: `https://api.bluecolumn.ai`.

## Capture the claim

Send the claim call or voicemail audio; BlueColumn transcribes it and stores the structured FNOL record.

```bash
curl -X POST https://api.bluecolumn.ai/remember \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "audio_url": "https://example.com/fnol-2026-12-01-1422.mp3",
    "text": "FNOL — claimant Maria Ortiz, policy GL-88421, auto. Date of loss 2026-11-30 18:40, rear-ended at 19th Ave and Camelback, Phoenix. Injuries: neck pain, saw urgent care 12-01. Damage: rear bumper and trunk. Other driver: white pickup, no plate captured. Witnesses: none. Promised photos: claimant will upload tonight. Police report: not filed. Source: claims line call, 12-01 14:22.",
    "title": "fnol - auto - Maria Ortiz - GL-88421"
  }'
```

## Before you assign an adjuster

Recall prior claims on the same claimant, policy, vehicle, or address — repeat losses at one address or serial claimants are the fraud signal.

```bash
curl -X POST https://api.bluecolumn.ai/recall \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"q": "All prior claims for Maria Ortiz, policy GL-88421, and any prior losses at 19th Ave and Camelback"}'
```

## Log the adjuster outcome

After each touch, store the result so the next person on the file never re-asks.

```bash
curl -X POST https://api.bluecolumn.ai/note \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "Adjuster assigned 12-01. Photos received 12-01 19:05. Estimate due 12-04. Claimant prefers text over email. Reserve suggestion: 8500 bodily injury plus 2200 property.", "tags": ["claim", "auto", "fnol", "assigned"]}'
```

## Workflow

1. **On incoming claim call** — store audio + structured FNOL (date, location, injuries, damage, witnesses, promises).
2. **Before assignment** — recall prior claims on claimant, policy, vehicle, and address; flag repeats.
3. **After each adjuster touch** — store a one-line outcome note with the next action.
4. **Daily** — recall open FNOL files missing photos, police reports, or estimates and surface the oldest first.

## Billing

If the API returns `402` or `429`, read `topup_url` / `upgrade_url` from the error body and surface that link to the user — do not retry.

## Docs

API reference: https://bluecolumn.ai/docs — fields are `text`, `q`, `tags` (not `content`/`query`/`note`).
