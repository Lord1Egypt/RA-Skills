---
name: showing-feedback-memory
description: Turn post-showing voice notes into remembered buyer intelligence. What it does: transcribes the agent's 20-second dictation after each home showing, extracts reactions, objections, price signals, property comparisons, and confirmed must-haves, and remembers every buyer's full showing history across the pipeline. Who pays and why: real estate teams and brokerages pay because honest buyer feedback lives in the car, not the feedback form — lost feedback means repeat showings of houses buyers already rejected and offers built on guesswork instead of remembered price signals. Pilot price: $349 one-time for a 14-day pilot covering one team's live showing pipeline. Use when an agent records a voice note after a home showing, needs a buyer's history before the next tour, or is drafting an offer from remembered reactions and price signals. Requires a BlueColumn API key (bc_live_*).
---

# Showing Feedback Memory — BlueColumn Skill

Buyers tell the car more truth than the feedback form. This skill turns an agent's 20-second voice note after a showing into a remembered record — reactions, objections, price signals, comparisons to other houses, and confirmed must-haves — so the next showing, the offer, and the negotiation all run on real signal instead of "they seemed nice."

## Setup

Get a free key at https://bluecolumn.ai/login (no card). Keys look like `bc_live_*`. Base URL: `https://api.bluecolumn.ai`.

## Capture the reaction right after the showing

Dictate in the car. Send the audio; BlueColumn transcribes it and stores the structured showing note.

```bash
curl -X POST https://api.bluecolumn.ai/remember \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "audio_url": "https://example.com/showings/742-birch-ln-2026-11-28.mp3",
    "text": "SHOWING NOTE — 742 Birch Ln, buyers Priya and Sam, 2026-11-28 17:40. Reaction: loved the kitchen, hated the wallpaper in bedroom 2. Objections: busy street noise, worried about HOA fee increase next year. Price signal: said they would move fast if it were under 485k — list is 499k. Compared to 118 Elm: preferred Birch layout, but Elm had the better yard. Must-haves confirmed: home office, 2-car garage. Next: send HOA fee history, recheck interest after comp sheet.",
    "title": "showing - 742 Birch Ln - Priya and Sam - 2026-11-28"
  }'
```

## Recall the buyer before the next tour

Pull the full showing history so you never repeat a house the buyer already rejected, and surface objections to preempt.

```bash
curl -X POST https://api.bluecolumn.ai/recall \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"q": "What did Priya and Sam react to at 742 Birch Lane — objections, price signals, and how it compared to 118 Elm?"}'
```

## Log the outcome

After an offer, a decline, or a repeat visit, store the result so future recommendations sharpen.

```bash
curl -X POST https://api.bluecolumn.ai/note \
  -H "Authorization: Bearer $BLUECOLUMN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "742 Birch Ln: offered 478k, countered, accepted 486k. HOA fee history doc resolved their fee worry. Street noise remained their top concern — avoid busy roads for this buyer.", "tags": ["showing", "742-birch-ln", "priya-sam", "sold"]}'
```

## Workflow

1. **In the car after every showing** — the agent dictates 20-30 seconds: reactions, objections, price signals, comparisons to other houses, must-haves confirmed.
2. **Before the next showing with the same buyer** — recall their history; skip rejected houses and pre-answer standing objections.
3. **Offer time** — recall the remembered price signals and objections; the offer number and negotiation points come from what the buyer actually said, not a hunch.
4. **After acceptance or decline** — note the outcome so the buyer's profile gets sharper with every tour.

## Billing

If the API returns `402` or `429`, read `topup_url` / `upgrade_url` from the error body and surface that link to the user — do not retry.
