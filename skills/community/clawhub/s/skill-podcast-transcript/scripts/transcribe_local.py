# -*- coding: utf-8 -*-
"""Transcribe local audio/video files with faster-whisper (fully local, no network service).

Usage:
  python transcribe_local.py --media <file> [file2 ...] --out <dir>
      [--model small] [--language auto] [--device cpu] [--compute-type int8]
      [--beam-size 5]

For each input file writes:
  <out>/<file-stem>/transcript.json   {"file","duration_seconds","language","segments":[...]}
  <out>/<file-stem>/transcript.txt    plain [start-end] text preview

All console output is ASCII so it is safe in Windows terminals (GBK or UTF-8).
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--media", nargs="+", required=True,
                    help="local audio/video file(s): mp3 m4a wav flac mp4 mov mkv ...")
    ap.add_argument("--out", required=True, help="output root directory")
    ap.add_argument("--model", default="small",
                    help="faster-whisper model: tiny base small medium large-v3 (default: small)")
    ap.add_argument("--language", default="auto",
                    help="'auto' to detect, or a code such as en, zh, ja (default: auto)")
    ap.add_argument("--device", default="cpu", help="cpu or cuda (default: cpu)")
    ap.add_argument("--compute-type", default="int8", help="int8, int8_float16, float16 ...")
    ap.add_argument("--beam-size", type=int, default=5)
    args = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[error] faster-whisper is not installed. Run: python -m pip install -r "
              "scripts/requirements.txt", flush=True)
        sys.exit(2)

    print("[status] loading ASR model: %s" % args.model, flush=True)
    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
    print("[status] model loaded", flush=True)

    lang = None if args.language.strip().lower() in ("", "auto") else args.language.strip()

    for path in args.media:
        path = path.strip().strip('"')
        if not os.path.isfile(path):
            print("[error] not a file: %s" % path, flush=True)
            continue
        stem = os.path.splitext(os.path.basename(path))[0]
        workdir = os.path.join(args.out, stem)
        os.makedirs(workdir, exist_ok=True)

        print("[status] transcribing: %s" % os.path.basename(path), flush=True)
        try:
            segments, info = model.transcribe(
                path,
                language=lang,
                beam_size=args.beam_size,
                vad_filter=True,
                word_timestamps=True,
            )
        except Exception as exc:  # decode errors, corrupt files, unsupported codecs
            print("[error] failed to decode/transcribe %s: %s" % (os.path.basename(path), exc),
                  flush=True)
            continue

        segs = []
        for seg in segments:
            words = []
            for w in (seg.words or []):
                words.append({"start": round(w.start, 3), "end": round(w.end, 3),
                              "word": w.word})
            segs.append({
                "start": round(seg.start, 3),
                "end": round(seg.end, 3),
                "text": (seg.text or "").strip(),
                "words": words,
            })
            if len(segs) % 20 == 0:
                print("[status] transcribed %d segments" % len(segs), flush=True)

        if not segs:
            print("[error] ASR returned no speech segments for %s; do not invent a "
                  "transcript." % os.path.basename(path), flush=True)
            continue

        data = {
            "file": os.path.basename(path),
            "duration_seconds": round(info.duration, 3),
            "language": info.language,
            "segments": segs,
        }
        jp = os.path.join(workdir, "transcript.json")
        with open(jp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)

        tp = os.path.join(workdir, "transcript.txt")
        with open(tp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("language: %s\nduration_seconds: %.3f\nsegments: %d\n\n"
                     % (info.language, info.duration, len(segs)))
            for s in segs:
                fh.write("[%08.1f-%08.1f] %s\n" % (s["start"], s["end"], s["text"]))

        print("[status] detected language: %s" % info.language, flush=True)
        print("[done] %s -> %s" % (os.path.basename(path), workdir), flush=True)
        print("[output] %s" % jp, flush=True)


if __name__ == "__main__":
    main()
