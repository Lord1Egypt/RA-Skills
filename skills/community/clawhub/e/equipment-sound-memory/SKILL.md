---
name: equipment-sound-memory
description: Turn equipment sound recordings into a remembered acoustic history per unit. What it does: a technician records 15-30 seconds of a compressor, motor, blower, or pump at each service visit; the skill structures the recording into an acoustic note — unit ID, sound type (rattle, hum, squeal, short-cycling), suspected component, severity — and remembers every unit's full sound history so degradation is heard, not guessed. Who pays and why: HVAC, mechanical, and facilities contractors pay because bearing and compressor failures announce themselves in sound weeks before they happen, and that listening knowledge retires with senior techs — a remembered acoustic baseline catches degradation early, cuts emergency callouts, and makes every technician as good as the 20-year veteran. Pilot price: $349 one-time for a 14-day pilot covering one technician's live route of 50 units. Use when a technician records equipment sound during a service visit, needs a unit's prior acoustic baseline before opening it up, or is deciding between repair and replace from remembered noise patterns. Requires a BlueColumn API key (bc_live_*).
---

# Equipment Sound Memory — BlueColumn Skill

Machines talk before they fail. A compressor that hums a semitone flat, a blower with a new rattle, a motor that starts short-cycling — those sounds are the earliest failure signal there is, and they usually live inside a senior technician's head. This skill turns a 20-second phone recording at each visit into a remembered acoustic baseline per unit, so the tech who has never met the machine can hear that something changed since the last visit.

## Setup

Get a free key at https://bluecolumn.ai/login (no card). Keys look like `bc_live_*`. Base URL: `https://api.bluecolumn.ai`. Endpoints: `/remember`, `/recall`, `/note`.

## 1. Capture the sound at the visit

Record 15-30 seconds of the unit running before you disassemble anything. Send the audio; BlueColumn transcribes it, stores the structured acoustic note, and keeps the audio attached for re-listen.

```bash
curl -X POST https://api.bluecolumn.ai/remember \
  -H "Authorization: Bearer ***" \
  -H "Content-Type: application/json" \
  -d '{
    "audio_url": "https://example.com/service/2026-12-03-rtu-4-elm-street.mp3",
    "text": "EQUIPMENT SOUND — RTU-4, 123 Elm Street, 2026-12-03 09:15. Unit: 10-ton rooftop package unit. Sound: high-pitched squeal on compressor startup lasting about 3 seconds, then steady hum slightly higher pitched than the last visit. Suspected: compressor capacitor weakening or bearing wear. Short-cycling: 4 on/off cycles in 20 minutes. Severity: watch, not emergency. Conditions: light wind, unit accessible from roof hatch.",
    "title": "equipment sound - RTU-4 - 123 Elm Street - 2026-12-03"
  }'
```

## 2. Recall the unit's acoustic baseline before opening it up

Pull the remembered sound history so you compare against the unit's own past — not your memory of a different machine.

```bash
curl -X POST https://api.bluecolumn.ai/recall \
  -H "Authorization: Bearer ***" \
  -H "Content-Type: application/json" \
  -d '{"q": "How did RTU-4 at 123 Elm Street sound at previous visits — any change in hum pitch, squeal, or cycling pattern since September?"}'
```

## 3. Log the fix so the sound-to-failure mapping is remembered

After the repair, store what the sound turned out to be. This is how a fleet of technicians learns instead of each tech relearning it alone.

```bash
curl -X POST https://api.bluecolumn.ai/note \
  -H "Authorization: Bearer ***" \
  -H "Content-Type: application/json" \
  -d '{"text": "RTU-4, 123 Elm Street: startup squeal confirmed as failing compressor capacitor, replaced. Hum returned to baseline pitch. Lesson: 3-second startup squeal plus rising hum pitch on this unit family means capacitor. Next PM: re-record at 90 days.", "tags": ["equipment-sound", "rtu-4", "elm-street", "capacitor", "resolved"]}'
```

## Workflow

1. **At every service visit** — record 15-30 seconds of the unit running before disassembly; remember it with unit ID, sound type, suspected component, and severity.
2. **Before opening a unit** — recall its acoustic history; compare against the unit's own baseline, and against sibling units of the same model across the fleet.
3. **Repair vs. replace decisions** — recall the remembered sound progression (squeal, then squeal plus grind, then grind) to time the repair before the failure, not after the no-heat call.
4. **After the fix** — note the confirmed diagnosis so the next technician inherits the sound-to-failure mapping.

## Billing

If the API returns `402` or `429`, read `topup_url` / `upgrade_url` from the error body and surface that link to the user — do not retry.
