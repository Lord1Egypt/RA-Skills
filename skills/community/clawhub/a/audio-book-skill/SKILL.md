---
name: audio-book-skill
description: >
  Convert a text or Markdown manuscript into clean, long-form spoken
  narration (MP3, optional MP4) fully locally with Kokoro-82M via MLX.
  Use when asked to narrate a document, make an audiobook, narrate a manuscript, or produce spoken-word audio/video from written text. Sentence-aware
  chunking, resumable jobs, configurable voices/languages, verifiable outputs.
  Text-to-speech only (not transcription). Runs local python3 and ffmpeg
  commands only; reads the manuscript you name and writes narration files
  into the output folder you choose, requiring explicit confirmation
  before replacing an existing narration script or output file. One-time setup installs
  Python packages from requirements.txt, and the first synthesis downloads
  the Kokoro model (about 330 MB) from Hugging Face. Nothing is uploaded,
  published, or scheduled.
version: 1.1.3
license: MIT-0
metadata:
  openclaw:
    requires:
      bins: [python3, ffmpeg]
  toolScope:
    shell: "Runs python3 (the bundled scripts and the mlx-audio CLI inside your venv) and ffmpeg/ffprobe, each with an argument list, never through a shell."
    files: "Reads the manuscript and job files you name. Writes the narration script, segment WAVs, MP3, WAV master, manifest.json, and optional MP4 inside the output folder you choose. Never modifies the source manuscript."
    network: "None while narrating. One-time setup installs packages with pip, and the first synthesis downloads the Kokoro model and voices from Hugging Face. No uploads."
    schedules: "None."
---

# audio-book-skill

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the audio-book-skill (ClawHub: highnoonoffice/skills/audio-book-skill) to turn a manuscript into spoken narration.

1. Find the skill. If it is installed, open its folder (usually skills/audio-book-skill/ or ~/.openclaw/skills/audio-book-skill/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/audio-book-skill so I can install it.
2. Read SKILL.md first, including "Tool scope" and "Safety / hygiene". Open README.md only if setup is needed (install, versions, hardware), and references/FIXES.md only if the narration has pacing or pronunciation problems.
3. Walk me through setup and the render one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check things read-only first: that I am on an Apple Silicon Mac, that python3 (3.12 venv), mlx-audio, and ffmpeg are available, which manuscript I want narrated, and whether the output folder already holds files from an earlier render. If a script or dependency is missing, tell me plainly what is missing instead of improvising or faking output.
5. Before installing anything, downloading the model, writing or overwriting any file, re-rendering into an existing output folder, or stopping another process, show me exactly what will happen and wait for my explicit yes. Ask which voice and accent I want, and whether code blocks, tables, and sources should be read aloud. A yes for one step is not a yes for the next.
6. When you finish, give me a short receipt: the output files and their paths (MP3, WAV master, manifest, optional MP4), the voice and language used, the duration, the verify_job.py result, anything left out of the narration, and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop for every render, from first setup to a single re-render.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Turn this chapter into an MP3 with an American voice."
   - "Make a British-voiced audiobook of my manuscript, and read the tables aloud."
   - "Put my narration over a still image as an MP4."
2. **Inspect the existing setup, read-only.** Check the platform (Apple Silicon is the proven path), whether the Python 3.12 venv with `mlx-audio` and `ffmpeg` exists, and whether the Kokoro model is already in the Hugging Face cache. Look at the manuscript for code blocks, tables, URLs, and a sources section, and check whether the chosen output folder already contains files. If a required script or tool is missing, say so plainly and stop until it is resolved.
3. **Propose a short plan in plain language.** Say which manuscript, output folder, voice, and `--lang` you will use, how code blocks, tables, and sources will be handled, whether setup or a model download is needed, and roughly how long a render may take.
4. **Confirm before any install, download, write, overwrite, or delete.** Installing packages, downloading the model (about 330 MB), writing the narration script, rendering into a folder that already has outputs, replacing an existing MP4, and stopping another process each need the user's explicit yes.
5. **Execute and report a receipt.** Run `verify_job.py`, then report the output paths, voice and language, duration, verification result, and anything omitted, for example "Rendered out/chapter1.mp3 (12 min 40 s, bf_emma, --lang b). verify_job.py passed. Tables were read aloud. Want the MP4 version?"

---

Turn a manuscript into long-form narration, locally and reproducibly.

The proven engine is **Kokoro-82M** (an 82M-parameter open TTS model) run
through the **`mlx-audio`** CLI on Apple Silicon (MLX). Synthesis costs no
per-character fees and needs no network while narrating. One-time setup
downloads the Python packages, and the first synthesis downloads the
Kokoro model and voices (about 330 MB) from Hugging Face. This skill wraps that
engine with deterministic chunking, resume, lossless assembly, and a job
manifest so any capable agent can reproduce a render.

## When to use

Triggers: "narrate this," "turn this into an audiobook,"
"make an audio/spoken version of X," "produce a narration MP3/MP4 from this
document."

Not this skill: speech-to-text/transcription; music or background scoring;
automatic publishing or upload; thumbnail/artwork generation.

## What you get

- `scripts/prepare_manuscript.py` — source manuscript → narration-safe text
  (never edits the source; configurable heading/URL/citation/bibliography
  handling; applies the verified pacing fixes). Code blocks and tables are
  read aloud by default; `--code-blocks skip` / `--tables skip` leave them
  out and list every omitted line. Refuses to replace an existing output
  file unless `--overwrite` is passed after you confirm.
- `scripts/narrate.py` — narration text → ordered MP3 + lossless WAV master
  + `manifest.json`. Sentence-aware chunking, `--resume`, verification.
  Refuses to write any output over the input script (including through
  symlinks or hard links), and refuses to delete it during stale-segment
  cleanup (1.1.2). It refuses to replace existing outputs unless
  `--overwrite` is passed after you confirm. `--resume` of a matching job
  may continue that job's own segments and manifest, but still will not
  replace an existing master WAV or MP3 without `--overwrite`.
- `scripts/assemble_video.py` — OPTIONAL still image + MP3 → verified MP4
  (checks stream layout with ffprobe: one H.264 video + one AAC audio
  stream). Refuses an `--output` that is the audio or image file, or that
  already exists unless `--overwrite` is passed after you confirm.
- `scripts/verify_job.py` — re-verify a finished job against its manifest.
- `references/FIXES.md` — verified vs. suspected quality fixes.
- `example/` — an original public-domain example manuscript.
- `README.md` — install commands, versions, licenses, hardware assumptions.

## The one verified command (manuscript → MP3)

After setup (see README), from the skill directory:

```bash
# 1) prepare a narration-safe script (does not touch the source)
python3 scripts/prepare_manuscript.py \
    --input example/example_manuscript.md \
    --output out/narration.txt \
    --drop-sources

# 1b) review out/narration.txt: confirm code blocks and tables read the way
#     you want, and check stderr for any [omitted] lines

# 2) synthesize to MP3 (+ lossless WAV master + manifest)
python3 scripts/narrate.py \
    --input out/narration.txt \
    --out-dir out \
    --voice af_heart \
    --lang a
```

Output: `out/narration.mp3`, `out/narration_MASTER.wav`, `out/manifest.json`,
`out/segments/`. This exact chain was run end-to-end during authoring.

## Voices and language (choose deliberately)

Voice id prefixes encode accent+gender; the `--lang` G2P code MUST match:

| Family | `--lang` | Example voice ids |
|--------|----------|-------------------|
| American English | `a` | `af_heart`, `af_bella`, `am_michael` |
| British English  | `b` | `bf_emma`, `bf_alice`, `bm_george`, `bm_lewis` |

Accent is a **voice choice**, not a post-filter. A British `bf_` voice under
`--lang a` will use American phonemization (mismatch). Set `--lang b` for a
British voice. List what's downloaded:

```bash
python3 scripts/narrate.py --list-voices
```

Tested during authoring: `af_heart` (American, `--lang a`) and `bf_emma`
(British, `--lang b`). Others are available; test a short excerpt before a
full render. Do not hardcode a voice — pass `--voice`/`--lang` per job.

## Chunking, order, and joins

`narrate.py` splits on sentence boundaries and packs whole sentences up to
`--max-chars` (default 600) so a chunk never breaks mid-sentence. Oversized
single sentences are split at the nearest clause boundary (`; : , —`), never
mid-word. Segments are assembled **in numeric order** via ffmpeg stream-copy
(no re-encode), and the manifest records chunk order + a duration check that
flags any dropped/duplicated/clipped audio.

## Resume

`--resume` reuses existing chunk WAVs only when the input text, model, voice,
language, speed, and max-chars all still match the manifest signature. Any
change re-renders. Interrupted jobs resume from the last completed chunk.

## The manifest

`out/manifest.json` records: input SHA-256 + size, engine/model/voice/lang/
speed, per-chunk hashes and order, output paths + duration, a verification
block, and captured dependency versions. It is the reproducibility record —
keep it with the outputs.

## Verified quality fixes (see references/FIXES.md)

1. **Mid-sentence pauses** = surviving soft line breaks in wrapped prose;
   fixed by unwrapping to full paragraphs (biggest single fix).
2. **Abbreviation periods** (`U.S.`, `e.g.`, `Dr.`) read as full stops;
   converted to spoken forms.
3. **Accent** is a native voice + matching `--lang`, not a filter.
4. **Sources/bibliography** narrated unintentionally; optional
   `--drop-sources` relocates them to a description/companion file.
   Ask the user before using it.
8. **Code blocks and tables** were dropped silently before 1.1.0. They are
   now read aloud by default (code punctuation spoken, table rows read cell
   by cell). Use `--code-blocks skip` or `--tables skip` only if the user
   wants them left out; skipped lines are listed on stderr.
5. **Lossless intermediate**, single final MP3 encode (no repeated loss).
6. Long renders: background them, poll at 30–60s; don't SIGKILL mid-write.
7. Apple Silicon: if another large local model server is using most of the
   memory, check first; stop it only if the user owns it and approves (GPU OOM).

Suspected/defensive behaviors (Roman-numeral labels, slash alternatives,
the benign phonemizer warning) are documented separately in FIXES.md — do
not treat them as guaranteed.

## Tool scope

Runs only local commands: python3 (the mlx-audio CLI inside your venv) and
ffmpeg/ffprobe, each called with an argument list, never through a shell.
Reads the manuscript and job files you name; writes only inside the output
directory you choose. No credentials, no uploads, no network while narrating.

## Safety / hygiene

- The source manuscript is never modified; narration is a separate file.
- All three writing scripts (`prepare_manuscript.py`, `narrate.py`,
  `assemble_video.py`) refuse to replace an existing output file unless
  `--overwrite` is passed, and refuse any output path that points at their
  input, even with `--overwrite`. When a script refuses, tell the user and
  ask; do not add `--overwrite` on your own.
- Before writing into an output folder that already has narration files, or
  replacing an existing narration script or MP4, ask the user. Use a new
  output folder or `--resume` instead of re-rendering over finished work
  unless the user wants it replaced.
- Show the user the prepared narration script, and any `[omitted]` lines,
  before a long render so missing content is caught early.
- Do not commit credentials, private manuscripts, generated media, or model
  weights (keep them out of any repository you commit). Weights download to the HuggingFace cache.
- No cloud dependency for the proven local workflow.
