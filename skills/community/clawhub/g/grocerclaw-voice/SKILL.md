---
name: voice
description: Turn Telegram voice notes into purchase previews with pluggable transcription.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎤"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
    envVars:
      - name: GROCERCLAW_ASR_CMD
        required: false
      - name: GROCERCLAW_ASR_LANG
        required: false
      - name: GROCERCLAW_LLM_URL
        required: false
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings.

# Voice notes → purchase (GrocerClaw)

Use this skill when the user sends a **voice note** over Telegram or asks to
turn an audio file (`.ogg`/`.mp3`/`.wav`) into a recorded purchase. Voice
notes in Spanish and English both go through the same extraction pipeline
(set `GROCERCLAW_ASR_LANG=es|en|auto` for the ASR command).

Run with `exec` (JSON output):

```bash
grocerclaw voice apply --text "<transcription>" --json
grocerclaw voice apply --text "<transcription>" --apply
grocerclaw voice note "<audio.ogg>" --json
grocerclaw voice note "<audio.ogg>" --apply
grocerclaw receipt undo <batch_id>
```

## Agent flow with Telegram voice notes

1. **If the channel (OpenClaw/gateway/Telegram) already delivers the
   transcription** of the voice note: run **`voice apply --text
   "<transcription>" --json`** first (preview). This is the preferred route.
2. **If there is no gateway transcription**:
   - If `GROCERCLAW_ASR_CMD` is configured (a command that receives the audio
     as `$1` and writes the transcription to stdout; whisper.cpp,
     faster-whisper, etc.): save/receive the audio on the host and run
     `voice note "<audio.ogg|mp3|wav>" --json` (preview). ASR timeout 120 s;
     `GROCERCLAW_ASR_LANG=es|en|auto` (default `auto`) is exported to the
     command (whisper.cpp: `-l "$GROCERCLAW_ASR_LANG"`). If it fails →
     `reason="asr_error"` + `asr_error` (do not invent text).
   - If there is no `GROCERCLAW_ASR_CMD` but the model at
     `GROCERCLAW_LLM_URL` declares `supports_audio` in `/models`: `voice
     note` sends the base64 audio to the LLM and gets transcription +
     extraction in one step (verbatim, in the audio's original language).
   - If no route exists → `ok=false, reason="no_asr"` with instructions
     (`action`/`instructions`): export
     `GROCERCLAW_ASR_CMD="whisper-cli ... -f \"$1\" -nt"` (whisper.cpp) or
     faster-whisper, or use an audio-capable model, or pass
     `voice apply --text "..."`. **NEVER invent the transcription.**
3. **Preview (without `--apply`, READ-ONLY)**: returns `ok`, `route`
   (`text`/`asr_cmd`/`llm_audio`), `transcription`, `store`, `date`,
   `items` (`product`, `qty`/`quantity`, `unit`, `price`/`unit_price` — null
   if `unpriced`, `line_total`, `category`), `items_count`, `total`,
   `lines_total`, `difference`, `difference_pct`, `warning` (>2 %),
   `warnings`, `unpriced_count`/`unpriced_items`, `extraction`
   (source/model/tokens), `applied=false`, `requires_confirmation=true`,
   `receipt_id=null`, `batch_id=null`. **It writes nothing to the DB.**
4. **Mandatory confirmation (confirm-before-write)**: show the user the
   transcription, the items with quantities/unit price, **total vs item
   sum**, discrepancy (`difference_pct`, warning if >2 %) and any
   `unpriced`. Ask explicitly whether to apply it. **NEVER run `--apply`
   without user confirmation.**
5. **Apply (`--apply`)**: creates **one receipt** (one `receipts` row +
   itemized items + expenses + inventory + prices when there is a store)
   with `action_log` kind `receipt_apply_batch`. Returns `receipt_id`,
   `batch_id` (`= receipt_id`), `action_log_id`, `expenses_count`,
   `expense_total`, `inventory`, `prices_updated`, `reconciliation`,
   `warnings`, final items.
6. **Undo**: `receipt undo <batch_id>` undoes the batch like a receipt
   (expenses voided with audit, inventory reverted, batch `undone=1`,
   receipt `applied=false`). If the user changes their mind, run it.
7. If `reason="no_llm"`: `GROCERCLAW_LLM_URL`/model is missing; show the
   exact `action`/`env`. Without LLM nothing is extracted or invented.
   `unpriced` items are applied without a price (never invent a price).

## Invariants

- Without ASR/transcription (`no_asr`) or without LLM (`no_llm`): no
  invented transcriptions, items or prices.
- `--apply` only after showing the preview and getting explicit confirmation.
- Any applied batch is reversible with `receipt undo <batch_id>`.
