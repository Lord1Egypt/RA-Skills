---
name: vowel-crypt
description: Generate deterministic speech-like mumbling, gibberish and nonverbal babble in nine languages from recorded vowel transitions, producing a WAV and optional timing JSON for game NPC dialogue, animatics, placeholder voice-over, alien chatter or lip-sync. Use when asked for a mumbling generator, fake dialogue, speech-shaped sound without real words, stylized dialect rhythm/intonation, reproducible vowel-bank audio, or word/vowel timings.
---

# Vowel Crypt

Vowel Crypt is a local, deterministic mumbling generator. It turns text into
speech-shaped babble by joining recorded vowel units and vowel-to-vowel
transitions: the rhythm, pauses and intonation follow the words, while no real
words are spoken. The same text, bank, dialect and seed always produce the same
bytes.

## Install the companion CLI

If `vowel-crypt --version` cannot find the CLI, install the pinned PyPI release
with pipx or run one command through uvx:

```sh
pipx install 'vowel-crypt==0.2.0'
# or without a permanent install:
uvx --from 'vowel-crypt==0.2.0' vowel-crypt --version
```

`python3 -m vowel_crypt ...` is equivalent when the package is installed.
Native-script rendering for Russian, Japanese, Mandarin and Arabic can call
local eSpeak NG (`espeak-ng`) and, for Japanese kanji, the `kakasi` command from
PyKakasi. Both are optional local tools; romanized fallbacks work without them.

## Quick start

A bank is a version-1 JSON file plus PCM WAV vowel units. Ask the user for their
bank, or use the demo bank in the project repository at
`examples/reference-bank/bank.json` (clone the repository if the user wants the
example audio and bank).

```bash
vowel-crypt validate --bank bank.json
vowel-crypt dialects
vowel-crypt render --bank bank.json --dialect es-CO \
  --text '¿Oíste la campana?' --seed 7 --out line.wav --timings line.json
vowel-crypt dialects --json
```

- `render` writes a mono 16-bit PCM WAV at 44.1 kHz and optional timing JSON
  with sentence type, word/vowel events and durations for mouth animation or
  editing.
- `validate` checks bank metadata, hashes, spans and referenced WAV files.
- `dialects` lists the documented phonetic and prosodic rules; `--json` emits
  the same catalogue as JSON.
- The nine target language presets are `en`, `es-CO`, `es-419`, `es-ES`, `pt`,
  `fr`, `de`, `ru`, `ja`, `zh`, `ar`; `it` is an optional extra preset.
  Presets are stylized cadence rules, not claims of an exact native accent.

## Agent workflow

1. Pick a bank for the speaker timbre and a dialect preset for cadence. Reuse
   the same bank across languages for a consistent speaker; assign a stable
   seed for repeatable takes.
2. Write short sentences or questions with the punctuation that should shape
   the cadence. Render each locale and keep each WAV paired with its timing
   JSON.
3. For inspection, pair with Gravewave Audio (`compare`) to open matched
   waveform/spectrogram images, flag hard vowel joins or suspicious pauses, and
   render the same seed again after changing the bank or preset. Audition
   flagged takes before shipping.
4. Use it for NPC dialogue, animatics, prototype voice-over, alien chatter or
   any scene that needs voice-shaped sound without real words. Do not present
   the output as translated or intelligible speech.

## Boundaries and licensing

The CLI is offline at render time; the recording bank supplies all audio. The
Python code is MIT licensed. The demo bank and README audio examples carry
CC BY-SA 3.0 with attribution in the repository; keep that provenance when
redistributing the demo bank or its derived audio. Use only banks and recordings
the user has the right to use, and never fetch unknown banks or URLs.
