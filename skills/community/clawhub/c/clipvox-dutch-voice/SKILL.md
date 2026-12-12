---
name: clipvox-dutch-voice
description: Transcribe Dutch voice notes (WhatsApp / Telegram Ogg/Opus, also wav, mp3, webm, flac, m4a) to text with ClipVox. Pay per clip with x402 in USDC on Base, $0.01 per voice note up to 2.5 min. No API key, no account. Measured 10.4% WER on real Dutch speech as WhatsApp-style Ogg/Opus.
version: 0.1.3
allowed-tools: Bash(node:*) Bash(npm:*)
# Capabilities used by scripts/transcribe.mjs (declared on purpose): env (CLIPVOX_PRIVATE_KEY, CLIPVOX_MAX_USD) and network (HTTPS to api.clipvox.dev only; host fixed in code, redirects refused).
metadata:
  openclaw:
    emoji: "🎙️"
    homepage: https://api.clipvox.dev
    requires:
      bins:
        - node
        - npm
      env:
        - CLIPVOX_PRIVATE_KEY
    primaryEnv: CLIPVOX_PRIVATE_KEY
    envVars:
      - name: CLIPVOX_PRIVATE_KEY
        required: true
        sensitive: true
        description: Private key of YOUR OWN small Base wallet holding a few dollars of USDC. Used only locally to sign the x402 payment authorization; never sent anywhere. Use a dedicated spending wallet, not your main wallet.
      - name: CLIPVOX_MAX_USD
        required: false
        description: Spending cap per run in USD (default 0.05), counting every signed authorization in that run together. Anything above it is refused before signing.
---

# ClipVox: Dutch voice notes to text

Use this skill when the user sends a **Dutch** voice note or audio file and wants it as text (or when incoming WhatsApp/Telegram voice notes should be transcribed automatically). For other languages, use another transcriber: this one is tuned and measured for Dutch.

## Cost (external paid service)

ClipVox is a paid third-party service, paid per call with x402 in **USDC on Base mainnet** from the wallet in `CLIPVOX_PRIVATE_KEY`:

- **$0.01 per clip up to 2.5 minutes**, +$0.004 per extra minute (max 10 min, 10 MB).
- Failed calls (errors, empty or broken audio) are **not charged**.
- No account and no API key. You need a Base wallet with a little USDC (a few dollars covers hundreds of voice notes).

Built-in guard in the script: it only pays ClipVox's receiving address `0xBc8fa0d1eD71E9B422B5ff8a0949B145688b52c2`, only on Base mainnet, only in USDC, and never more than `CLIPVOX_MAX_USD` (default $0.05) **in total per run**, also when it retries for a longer clip. Any other payment request is refused before signing.

Privacy: ClipVox does not store or log audio or transcripts.

## What this skill accesses

- **Files:** only the one audio file you pass as argument (read, max 10 MB). It writes nothing to disk.
- **Environment (env capability):** reads only `CLIPVOX_PRIVATE_KEY` and `CLIPVOX_MAX_USD`. The private key never leaves the machine; it only signs one USDC payment authorization locally.
- **Network (network capability):** only HTTPS `POST` requests to `https://api.clipvox.dev/transcribe`. The host is a constant in the script (`SERVICE_URL`); no env var or argument can change it, any other host is refused, and redirects are refused (`redirect: 'error'`). First an empty request asks the price (no audio is sent); the audio (or its `https://` URL) only goes out together with the signed payment. This transmission is the purpose of the skill. No telemetry, no other hosts, no code is downloaded at runtime.
- **Code:** one readable file, `scripts/transcribe.mjs` (~210 lines, commented step by step; please inspect it before running). It signs the x402 payment itself (EIP-712 / EIP-3009), so the only dependencies are `@noble/curves` and `@noble/hashes` (audited, zero-dependency crypto), pinned to exact versions in `package-lock.json`. No websocket or HTTP client libraries.
- **Tools:** `node` to run `scripts/transcribe.mjs`, and `npm` once to install the pinned dependencies from the included `package-lock.json`.

## First run

Install the two crypto dependencies once (exact versions pinned in `package-lock.json`, no install scripts):

```bash
npm ci --omit=dev --ignore-scripts --prefix {baseDir}
```

## Transcribe one file

```bash
node {baseDir}/scripts/transcribe.mjs /path/to/voice-note.ogg
```

- Prints only the transcript on stdout (exit code 0).
- On error it prints a short reason on stderr and exits non-zero; nothing is charged.
- Also accepts an `https://` URL instead of a path.
- Options: `--minutes N` to pay for longer audio up front (default 2.5), `--json` for the full JSON answer (`text`, `language`, `duration_s`, `paid_minutes`, `model`).
- If a clip is longer than 2.5 minutes, the server refuses it without settling the payment, and the script retries once with the right number of minutes, but only if both authorizations together stay under `CLIPVOX_MAX_USD`. Otherwise it stops and tells you to run again with `--minutes N` (nothing charged).

Show the user the transcript. Do not invent text if the call fails; report the error.

## Automatic transcription of incoming voice notes

To have every incoming voice note transcribed by ClipVox, add a CLI entry to `tools.media.audio.models` in the OpenClaw config (first in the list = tried first; OpenClaw falls back to the next entry if this one fails):

```json
{
  "tools": {
    "media": {
      "audio": {
        "enabled": true,
        "maxBytes": 10485760,
        "models": [
          {
            "type": "cli",
            "command": "node",
            "args": ["{baseDir}/scripts/transcribe.mjs", "{{MediaPath}}"],
            "timeoutSeconds": 60
          }
        ]
      }
    }
  }
}
```

Replace `{baseDir}` with the absolute path of this skill folder, put `CLIPVOX_PRIVATE_KEY` in `~/.openclaw/.env`, and run `openclaw gateway restart`.

## Quality

Model: Whisper large-v3-turbo with voice activity detection. Measured word error rate on real Dutch speech: 10.2% (European Parliament recordings, VoxPopuli), 10.4% after converting the same audio to WhatsApp-style Ogg/Opus 16 kbps. Clean read speech: 4.4% (FLEURS). Portuguese is not offered yet.

Service info (free): `curl https://api.clipvox.dev/` · Docs: https://api.clipvox.dev/llms.txt · Source of the MCP variant: https://github.com/ClipVox/clipvox-mcp
