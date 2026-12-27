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

The agent-facing walkthrough is in [SKILL.md](SKILL.md).

Convert a text/Markdown manuscript into clean, long-form spoken narration
(MP3, optional MP4) fully locally with **Kokoro-82M** via **MLX**. No cloud
API, no per-character billing, no network while narrating. One-time setup
downloads the packages below, and the first synthesis downloads the Kokoro
model (about 330 MB) from Hugging Face. Text-to-speech only.

See `SKILL.md` for the agent-facing workflow. This README covers install,
verified versions, licenses, and hardware.

---

## Hardware assumptions

- **Apple Silicon Mac** (M-series). MLX is Apple-Silicon-only; Kokoro-82M
  runs on the integrated GPU via Metal.
- Kokoro-82M is small (~330 MB in bf16). It runs comfortably in a few GB.
  The practical constraint is contention: another large local model server
  holding most of unified memory can OOM Kokoro's Metal buffer. Check memory
  use first (memory_pressure or Activity Monitor). Stop such a process only
  if it is yours, nothing depends on it, and you approve; otherwise wait or
  render later.
- ffmpeg for assembly/encoding (CPU; negligible).

Non-Apple-Silicon hosts are out of scope for the proven path. The Kokoro
model and the chunking/assembly logic are portable in principle, but only
the MLX/`mlx-audio` path is verified here.

## Install (verified commands)

Use a dedicated virtualenv on **Python 3.12** (not 3.13+). Kokoro's G2P
frontend (`misaki` → spaCy → thinc → blis) has historically lacked prebuilt
wheels for the newest Python, failing to compile. If `pip install` dies with
a Cython error in `blis/py.pyx`, that's the cause — use 3.12.

```bash
# 1) Python 3.12 (Homebrew example)
brew install python@3.12

# 2) dedicated venv
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip

# 3) engine + English G2P frontend
pip install -r requirements.txt   # mlx-audio==0.5.3, misaki[en]==0.9.4 (verified versions)

# 4) ffmpeg (Homebrew)
brew install ffmpeg
```

The Kokoro model weights and voice files download automatically on first
synthesis into the HuggingFace cache
(`~/.cache/huggingface/hub/models--mlx-community--Kokoro-82M-bf16/`). They
are NOT committed to this repo.

## Verified dependency versions

Authored and end-to-end tested against:

| Component | Version |
|-----------|---------|
| Python | 3.12.14 |
| mlx-audio | 0.5.3 |
| mlx | 0.32.2 |
| misaki | 0.9.4 |
| torch | 2.14.0 (pulled by mlx-audio) |
| spaCy | 3.8.16 |
| numpy | 2.5.3 |
| ffmpeg | 8.0.1 |
| model | `mlx-community/Kokoro-82M-bf16` |

Newer versions may work; these are the confirmed-good pins.

## Quick start

```bash
mkdir -p out

# Refuses to replace an existing out/narration.txt unless --overwrite is
# passed (only after the user confirms). Code blocks and tables are read
# aloud by default; add --code-blocks skip or --tables skip to leave them
# out, and check stderr for the [omitted] list.
python3 scripts/prepare_manuscript.py \
    --input example/example_manuscript.md \
    --output out/narration.txt \
    --drop-sources

# Refuses to write over its input script, and refuses to replace existing
# outputs in out/ unless --overwrite is passed (only after the user
# confirms). Use a new --out-dir, or --resume to continue a matching job.
python3 scripts/narrate.py \
    --input out/narration.txt \
    --out-dir out \
    --voice af_heart --lang a

# optional: still image + audio -> MP4 (checks the MP4 has one H.264 video
# stream and one AAC audio stream). Refuses an --output that is the audio or
# image, or that already exists unless --overwrite is passed.
python3 scripts/assemble_video.py \
    --audio out/narration.mp3 \
    --image path/to/still.jpg \
    --output out/narration.mp4

# re-verify a finished job
python3 scripts/verify_job.py --job-dir out
```

If the interpreter running the scripts is different from the venv that has
`mlx-audio`, point `narrate.py` at the right one: `--python /path/to/.venv/bin/python3`.

## Scripts

| Script | Role |
|--------|------|
| `prepare_manuscript.py` | Source → narration-safe text. Never edits the source. Configurable heading/URL/citation/bibliography handling; reads code blocks and tables aloud by default (`--code-blocks`, `--tables`); refuses to overwrite an existing output without `--overwrite`; applies verified pacing fixes. |
| `narrate.py` | Narration text → ordered MP3 + WAV master + manifest. Sentence-aware chunking, `--resume`, duration verification. Refuses output paths that alias the input script and refuses to replace existing outputs without `--overwrite` (since 1.1.1). |
| `assemble_video.py` | Optional still + MP3 → verified MP4, including an ffprobe stream-layout check. Refuses an output that aliases the audio or image, or exists, without `--overwrite` (since 1.1.1). |
| `verify_job.py` | Re-verify a finished job dir against its manifest. |

## Configuration surface (all explicit, no machine-specific paths baked in)

- Manuscript, output dir, voice, language, model, speed, chunk size:
  command-line flags.
- Heading / URL / citation / bibliography treatment: `prepare_manuscript.py`
  flags (`--url-mode`, `--citation-mode`, `--drop-sources`). Meaningful
  attribution is retained by default; dropping sources from narration
  relocates them (keep them in a description/companion file).
- Code blocks and tables: `--code-blocks speak|skip` and `--tables
  speak|skip` (both `speak` by default since 1.1.0). Skipped lines are
  listed on stderr so nothing is dropped silently.

## Licenses

- **This skill's code:** MIT (see `LICENSE`).
- **Kokoro-82M model:** Apache-2.0 (per the model's HuggingFace card).
  Verify the license on the model card you download before redistribution.
- **mlx-audio / MLX:** MIT (verify on the upstream repositories).
- **misaki / spaCy:** MIT (verify upstream).
- **Example manuscript** (`example/example_manuscript.md`): original,
  released into the public domain for this skill's tests and demos.

You are responsible for the rights to any manuscript you narrate and for
complying with the model and dependency licenses in your context.

## What this skill does NOT do

No transcription/STT, no automatic publishing or upload, no release
scheduling, no thumbnail/artwork generation, no background music, and no
paid-service dependency for the proven local workflow.

## Do not commit

Credentials, private manuscripts, generated audio/video, or downloaded model
weights. Keep these out of any repository you commit.

## Changelog

- **1.1.2** — Stale-segment cleanup now protects the input script. Before
  anything is written or deleted, `narrate.py` adds every existing
  `seg_NNNN.wav` / `seg_NNNN_*.wav` file that cleanup could delete
  (including leftovers from an earlier, longer render that `--overwrite`
  removes) to its input-collision check, and refuses with exit 2 if the
  input script is one of those files, sits anywhere inside the segments
  folder, or a cleanup candidate is a symlink, even with `--overwrite`.
  Right before each deletion, cleanup also re-checks that the file is not
  a symlink, is not the input script (resolved path or hard link), and
  resolves strictly inside the segments folder.
- **1.1.1** — Output protection enforced in code. `narrate.py` and
  `assemble_video.py` gain `--overwrite` (off by default), reject output
  paths that alias an input through the same path, a symlink, or a hard
  link, and reject symlink destinations. `narrate.py` checks
  `manifest.json`, the master WAV, the MP3, and segment WAVs before writing
  anything; `--resume` of a matching job may continue that job's segments
  and manifest but still will not replace an existing master WAV or MP3
  without `--overwrite`. ffmpeg now runs with `-n` unless `--overwrite` is
  passed, and the concat list uses a unique temporary file. An `--overwrite`
  re-render now clears each chunk's previous segment WAV (and any stale CLI
  output) before re-synthesizing it, so the old audio is not joined onto the
  new audio; with `--overwrite`, segments left by an earlier, longer render
  are removed too. `assemble_video.py`
  now verifies the output stream layout with ffprobe (one H.264 video stream,
  one AAC audio stream). Description wording clarified.
- **1.1.0** — Library Prompt and 5-step walkthrough; code blocks and tables
  read aloud by default; `prepare_manuscript.py` refuses to replace an
  existing output without `--overwrite`; stricter `verify_job.py`.

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
