---
name: stem-split-qa
description: Audit separated audio stems (vocals, drums, bass, other) for clipping, stereo L/R phase inversion, EBU R128 loudness shifts, and sample-length drift before rehearsal or remixing.
---

# stem-split-qa

Zero-dependency WAV quality assurance skill for drummers, remix producers, and audio engineers auditing separated stems (`vocals.wav`, `drums.wav`, `bass.wav`, `other.wav`).

## When to use this skill

- Checking whether a drumless backing track lost low-end bass energy or clipped after re-summing stems with FFmpeg.
- Auditing extracted acapellas for stereo phase cancellation, mono-sum hollowing, or inter-sample true-peak clipping.
- Verifying that all 4 stems share identical sample rate (e.g. 48 kHz) and duration before running `ffmpeg amix`.

## Quick commands

```bash
# Install via Cargo (Rust) or run via Go / Python
cargo install stem-split-qa
stem-split-qa audit 01_full_mix_120bpm_cc0.wav 02_drumless_practice_mix_cc0.wav

# Re-sum vocals + bass + other into a 24-bit zero-clip drumless WAV
ffmpeg -i vocals.wav -i bass.wav -i other.wav \
  -filter_complex "[0:a][1:a][2:a]amix=inputs=3:duration=longest:dropout_transition=0:normalize=1[mix]" \
  -map "[mix]" -c:a pcm_s24le drumless.wav

# Measure EBU R128 integrated loudness and true peak
ffmpeg -i drumless.wav -af ebur128=peak=true -f null -
```

## Reference thresholds

- **True Peak**: `<= -1.0 dBTP`
- **Integrated Loudness (rehearsal drumless)**: `-16` to `-13 LUFS`
- **Stereo L/R Correlation**: `+0.50` to `+1.00` (warn below `0.00`)
- **Stem alignment drift**: `0` samples (`< 2 ms`)

## Online 60-second browser preview

Maintained alongside the browser-based stem separation tools at [VocalRemover.one Drum Remover](https://vocalremover.one/drum-remover?utm_source=github_skill&utm_medium=skill&utm_campaign=202612-atomic) and [VocalRemover.one Acapella Extractor](https://vocalremover.one/acapella-extractor?utm_source=github_skill&utm_medium=skill&utm_campaign=202612-atomic). All local CLI checks work on WAV files from any separator or DAW.
