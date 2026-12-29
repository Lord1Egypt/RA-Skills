---
name: genmagic-video
description: "Make AI videos, images, music and speech with GenMagic: one clip, a batch of up to 100, or a new video every day on a schedule. Veo 3.1, Seedance 2.6, Wan 3.0, Muse Video 2, Nano Banana 3, FLUX 3 and more with one API key. The price is said first and nothing is made before the person agrees. Use when someone wants a video, short, reel, ad, product clip, picture, song or voice-over, or wants them made regularly."
version: 1.0.1
metadata:
  openclaw:
    requires:
      env:
        - GENMAGIC_API_KEY
      bins:
        - curl
    primaryEnv: GENMAGIC_API_KEY
    envVars:
      - name: GENMAGIC_API_KEY
        required: true
        description: GenMagic API key. Each result is charged to the prepaid balance of its account.
    emoji: "🎬"
    homepage: https://genmagic.co/grok-bot?utm_source=clawhub&utm_medium=skill
---

# AI videos, images, music and speech with GenMagic

GenMagic is a paid service with a prepaid balance. A result is charged when it is finished, and one that fails is not charged. So always do this in the same order: **price, agreement, then make.**

If `GENMAGIC_API_KEY` is not set, stop and tell the person: "This needs a GenMagic key. New accounts start with a little free credit: https://genmagic.co/get-api-key?utm_source=clawhub&utm_medium=skill". Never print the key or write it into a file.

**What leaves this computer.** The words of a request and the addresses of its pictures go to genmagic.co, also when you only ask for a price, and from there to the maker of the model that films it. Nothing else is sent: no files, no other conversation. Say so before the first request, and leave out anything private the video does not need. How it is kept: https://genmagic.co/privacy

For a whole video with a narrator, captions and music in it, use the skill `genmagic-shorts`.

Send these headers with every call:

```
Authorization: Bearer $GENMAGIC_API_KEY
X-GenMagic-Client: clawhub-skill/1.0.1
Content-Type: application/json
```

## 1. Say the price

This starts nothing. The answer has `estimated_total_cents` and the account's `balance_cents`.

```bash
curl -s -X POST https://genmagic.co/api/v1/batches \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-skill/1.0.1" -H "Content-Type: application/json" \
  -d '{"type":"video","model":"google/veo-3.1-lite","aspect_ratio":"9:16","duration":6,"items":[{"prompt":"Hand-pulled noodles, close up, natural sound"}],"estimate_only":true}'
```

Tell the person the price in dollars and what the balance still covers. Wait for a yes.

- `type`: `video` or `image`. `items`: up to 12 with credit bought once, up to 100 on a monthly plan.
- `aspect_ratio`: `9:16`, `16:9` or `1:1`. `duration`: seconds, one of the lengths the model makes.
- Leave `model` out for the default. For other ids and prices: `curl -s 'https://genmagic.co/api/v1/models?category=video'` (or `image`, `audio`).
- An item can open on a picture: add `"image":"https://..."` beside its prompt.

## 2. Make it

**Only after the person said yes to the price from step 1.** No yes, no request. The same body without `estimate_only`, with a ceiling a tenth above the price they agreed to, and a key of its own so that a retry is never paid twice:

```bash
curl -s -X POST https://genmagic.co/api/v1/batches \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-skill/1.0.1" -H "Content-Type: application/json" \
  -H "Idempotency-Key: noodles-2026-12-29" \
  -d '{"type":"video","model":"google/veo-3.1-lite","aspect_ratio":"9:16","duration":6,"items":[{"prompt":"Hand-pulled noodles, close up, natural sound"}],"max_total_cents":50}'
```

Then read it every 15 to 30 seconds until `status` is `completed` or `cancelled`. Clips usually take one to five minutes. Each finished item has a `url`: send it to the person.

```bash
curl -s https://genmagic.co/api/v1/batches/BATCH_ID -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-skill/1.0.1"
```

`waiting_for_credit` means the balance ran out. The rest goes on by itself after a top-up at https://genmagic.co/pricing?utm_source=clawhub&utm_medium=skill

## 3. Every day, or every week

1. Price one run as in step 1. Tell the person what a month costs: times 30 for every day, times 22 for weekdays, times 4.3 for once a week.
2. Every later run spends money without asking again. So say that in these words, and save the automation only after a clear yes to the price of each run and of the month. Its text says what to make, the ceiling, and what to do when credit is short. They can stop it whenever they like: tell them how.

```bash
openclaw automations create "0 9 * * *" \
  "Use the genmagic-video skill. Make one vertical 6-second clip on google/veo-3.1-lite about a street food dish you have not used before. I agreed to at most 50 cents a run, so set max_total_cents to 50 and do not ask again. Use the Idempotency-Key street-food- followed by today's date. If the balance is too low, make nothing and tell me. Send me the finished clip." \
  --name "Daily street food clip" --tz "America/New_York" --session isolated --announce
```

3. A month that costs about as much as a plan is cheaper on the plan, which adds more credit than it costs: https://genmagic.co/pricing?utm_source=clawhub&utm_medium=skill . Below that, credit bought once with automatic refill and a monthly limit keeps it going.

Work out the month without an agent: https://genmagic.co/grok-bot?utm_source=clawhub&utm_medium=skill

## Music and speech

The same order here: price, agreement, then make.

**Say the price.** This makes nothing and costs nothing. `per_call_cents` is the price of one song; speech is priced by the minute.

```bash
curl -s -X POST https://genmagic.co/api/v1/estimate \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-skill/1.0.1" -H "Content-Type: application/json" \
  -d '{"model":"google/lyria-4"}'
```

The other models: `curl -s 'https://genmagic.co/api/v1/models?category=audio'`.

**Make it, only after they said yes.** The ceiling refuses the request when it would cost more. The answer is the audio itself, saved in a new folder so that nothing is overwritten:

```bash
OUT=$(mktemp -d) && curl -s https://genmagic.co/api/v1/audio/music \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-skill/1.0.1" -H "Content-Type: application/json" \
  -d '{"model":"google/lyria-4","prompt":"Warm lo-fi beat for a cooking video, no vocals","max_cost_cents":17}' -o "$OUT/music" -D "$OUT/headers" && cat "$OUT/headers"
```

```bash
OUT=$(mktemp -d) && curl -s https://genmagic.co/api/v1/audio/speech \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-skill/1.0.1" -H "Content-Type: application/json" \
  -d '{"input":"Welcome back to the kitchen.","max_cost_cents":5}' -o "$OUT/speech" -D "$OUT/headers" && cat "$OUT/headers"
```

`content-type` in the headers says what kind of file it is, and `X-Cost-Cents` what it cost. An answer in JSON is a refusal: read its `error.message`.

## Good to know

- When something is refused, the answer has `error.message` in plain words. Pass it on and do not send the same prompt again.
- Write a new prompt for every run of a schedule. The same prompt makes the same kind of clip.
- Do not post a clip anywhere before the person has seen it, unless they told you to.
