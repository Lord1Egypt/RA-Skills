---
name: gravewave-audio
description: Synthesize original non-musical foley sound effects (keyboard, typewriter) deterministically from a seed, render raw and refined versions of the same event schedule, compare two WAV files with matched waveform/spectrogram plots and JSON metrics, and apply deterministic offline repairs (rumble high-pass, clipping prevention, boundary fades). Use when asked to generate, synthesize, repair or A/B compare a sound effect by code, inspect a spectrogram with vision, measure clipping/peak/RMS/band energy/transients, or clean up a WAV without touching the input.
---

# Gravewave Audio

Deterministic, offline SFX toolkit. Synthesizes non-musical foley from noise
bursts and inharmonic damped resonators; no private game assets are used or
needed. Outputs 48 kHz, 16-bit PCM, mono WAV.

## Install the companion CLI

If `gravewave --version` cannot find the CLI, install the pinned PyPI release
with pipx or run one command through uvx:

```sh
pipx install 'gravewave-audio==0.1.1'
# or without a permanent install:
uvx --from 'gravewave-audio==0.1.1' gravewave --version
```

`python3 -m gravewave_audio ...` is equivalent when the package is installed.

## Commands

```bash
# Raw vs refined from the same seed and event schedule
gravewave synth --preset keyboard --seed 7 --out DIR
gravewave synth --preset typewriter --seed 7 --out DIR

# Matched comparison of two WAV files
gravewave compare BEFORE.wav AFTER.wav --out DIR [--title "Keyboard seed 7"]

# Deterministic offline repair (never overwrites the input)
gravewave repair INPUT.wav --out DIR [--name repaired] \
  [--highpass 60] [--ceiling-dbfs -1.0|off] [--fade-in-ms 3] [--fade-out-ms 8]
```

## Artifacts

| Command | Files |
| --- | --- |
| `synth` | `raw.wav`, `refined.wav`, `render.json` (preset, seed, event schedule, sha256) |
| `compare` | `compare.json`, `waveform.png`, `spectrogram.png`, `before.wav`, `after.wav` |
| `repair` | `<name>.wav`, `<name>.json` (input sha256, settings, before/after metrics, delta) |

## Give a vision-capable agent a repeatable sound pass

1. Generate the raw and refined takes from one seed and retain `render.json`.
2. Open `waveform.png` and `spectrogram.png` as images. Compare event timing, sustained tonal bands, the attack, and the decay. Use `compare.json` to confirm exact levels and measurements.
3. Pick the smallest change that addresses an observed defect. Keep the seed and source audio. Re-run the comparison and report the before and after files for audition.

## Reading the metrics

`compare.json` and `repair.json` report descriptive numbers per file:

- `clipped_samples` / `clip_events`: samples and contiguous runs with `|x| >= 0.999` full scale.
- `peak_dbfs`, `rms_dbfs`, `crest_db`, `dc_offset`: levels relative to full scale
  (digital silence floors at `-120` dBFS).
- `band_energy_dbfs`: RMS per band (`sub_20_60`, `low_60_250`, `mid_250_2000`,
  `high_2000_8000`, `air_8000_nyquist`), contiguous above 20 Hz.
- `length_samples`, `length_seconds`, `sample_rate`, `channels`.
- `transients`: `count`, `onset_times_seconds`, `max_rise_db`,
  `onset_rate_per_second` from a 5 ms RMS envelope with a 6 dB rise gate and 25 ms merge.

The paired plots share physical scales: time in seconds, amplitude in full scale
(1.0 = 0 dBFS), frequency in kHz up to the lower Nyquist (capped at 20 kHz), and
spectrogram level fixed at -110..0 dBFS (referenced to a full-scale sine, 20 ms
window). Multichannel files are displayed as a mono downmix; metrics use all
channels.

These measurements describe signal changes. Audition the two versions at similar loudness to judge which works for the scene.

## What `raw` vs `refined` means

Both files come from the same seed, preset and keystroke schedule (same onsets
and release times). `raw` is a simplified render with a steady low tonal rumble
(25 Hz + 45 Hz) and abrupt boundaries. `refined` keeps the same events and adds
layered noisy clicks, scrape and low-body noise, inharmonic resonances, tactile
thump, subtle per-event variation, a short early reflection, a 50 Hz high-pass,
bus compression, soft saturation, a -1 dBFS peak ceiling and 3 ms / 8 ms fades.
Either version is deterministic: same preset + seed + version = identical bytes
(`render.json` records the event schedule and SHA-256 hashes).

## Repair guidance

Use `repair` only for corrections you can justify and verify:

- `--highpass HZ` (default 60, `0` disables): removes low tonal rumble. Check
  `band_energy_dbfs.sub_20_60` in the report before/after; avoid cutoffs near
  wanted body resonances.
- `--ceiling-dbfs` (default -1.0, `off` disables): transparent peak attenuation
  so no sample reaches full scale. This is the only step that guarantees
  `clipped_samples == 0`; high-pass/fades alone can reshape full-scale samples
  without removing clipping.
- `--fade-in-ms` / `--fade-out-ms` (default 3 / 8, `0` disables): sin^2 ramps
  that bring both boundaries to zero.

The input file is hashed before writing and never modified; repair refuses to
write over an input. `before` metrics stay in the JSON report for comparison.

## Optional recorded source

If the user supplies a legal recorded WAV, or explicitly selects the CC0
keyboard example bundled in the project's `assets/readme/recorded.ogg`, convert
compatible formats to PCM WAV with FFmpeg, run repair only for a diagnosed
defect, keep the source and its provenance with the user's project, and listen
against the procedural cue. Do not fetch arbitrary URLs or treat unknown
downloads as hidden defaults; ask the user for the file or provenance instead.

## File requirements

- Reads uncompressed PCM WAV only (8/16/24/32-bit); outputs 16-bit PCM WAV.
  No MP3/OGG decoding, no ffmpeg requirement, no network access.
- `--out` must be a writable directory; file names are validated and writes are
  atomic within the output directory.
- Only `keyboard` and `typewriter` presets exist. Samples from disk are not
  required; to include real recordings, compare or repair them as separate WAVs
  and treat them as alternate references, never as hidden defaults.
