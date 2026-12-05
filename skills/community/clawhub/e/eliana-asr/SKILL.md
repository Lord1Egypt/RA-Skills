---
name: eliana-asr
description: Transcribe Vietnamese speech to text locally on a CPU with Eliana-ASR-1.0-vi (353M parameters). Any length, WAV/FLAC/OGG/MP3 (M4A and video with ffmpeg); the audio never leaves the machine.
version: 1.0.3
allowed-tools: Bash(python3 scripts/transcribe.py:*), Bash(python scripts/transcribe.py:*)
metadata:
  openclaw:
    emoji: "🎙️"
    homepage: https://huggingface.co/nhathoangdev/Eliana-ASR-1.0-vi
    requires:
      anyBins: [python3, python]
---

# Eliana-ASR: Vietnamese speech to text

Use this skill when the user wants Vietnamese audio or video turned into text: meetings, interviews, lectures,
voice notes, podcasts. It runs [Eliana-ASR-1.0-vi](https://huggingface.co/nhathoangdev/Eliana-ASR-1.0-vi)
through the [`eliana-asr`](https://pypi.org/project/eliana-asr/) Python package, on the local CPU (or a GPU if
present). Nothing is sent to an external service.

Output is **lower-case Vietnamese words, without punctuation or capitalization, numbers written as words**.
If the user wants a readable document, add punctuation and capitalization yourself afterwards, without changing
the words. The model is for Vietnamese only.

## Setup (once)

```bash
pip install -r requirements.txt          # installs eliana-asr (Python 3.10+, pulls PyTorch)
```

`ffmpeg` is needed only for M4A, AAC, WebM and video files. The first run downloads the model from Hugging Face
(about 1.1 GB, cached afterwards).

## Transcribe files

```bash
python scripts/transcribe.py meeting.mp3                     # prints the transcript
python scripts/transcribe.py a.wav b.m4a --json              # one JSON line per file
python scripts/transcribe.py lecture.mp4 --output transcripts/   # also writes transcripts/lecture.txt
```

With `--json` each line is `{"file", "text", "duration_seconds", "processing_seconds"}`. Long audio is fine:
the package cuts it at quiet points into pieces of at most 28 seconds. Loading the model takes several seconds,
so pass all files in one call (`python scripts/transcribe.py *.mp3`); after that a 60-second file takes about
2–3 seconds on a laptop CPU. Add `--device cuda` (or `mps`) to use a GPU.

## What this skill accesses

- **Reads** the audio files you pass to it. **Writes** only the `.txt` files asked for with `--output`.
- **Network:** only the model download from Hugging Face on first use (`nhathoangdev/Eliana-ASR-1.0-vi`); after
  that it works offline. It starts no server and opens no port; audio and transcripts stay in the process.
- No credentials or environment variables are needed.

## Notes

- Model weights are licensed **CC BY-NC-SA 4.0 (non-commercial use only)**; the audio encoder comes from
  google/embeddinggemma-2 (Apache 2.0). Tell the user before using it for commercial work.
- Accuracy is best on clear speech; strong background music, many overlapping speakers and specialised jargon
  (product names, acronyms, English terms) are recognised less accurately.
- For live microphone streaming (0.48-second chunks), use the Python package directly:
  `ElianaASR.from_pretrained(...).stream()`; see the package README.
