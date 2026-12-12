# -*- coding: utf-8 -*-
"""Transcribe local media with faster-whisper (shared core for highlight clipper).

Same interface as podcast-transcript skill:
  python transcribe_local.py --media <file> [files...] --out <dir> [--model small]
      [--language auto] [--device cpu] [--compute-type int8]
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--media", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="small")
    ap.add_argument("--language", default="auto")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--compute-type", default="int8")
    ap.add_argument("--beam-size", type=int, default=5)
    args = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[error] faster-whisper not installed: python -m pip install -r "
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
            segments, info = model.transcribe(path, language=lang,
                                              beam_size=args.beam_size,
                                              vad_filter=True, word_timestamps=True)
        except Exception as exc:
            print("[error] decode/transcribe failed: %s" % exc, flush=True)
            continue
        segs = []
        for seg in segments:
            segs.append({"start": round(seg.start, 3), "end": round(seg.end, 3),
                         "text": (seg.text or "").strip(),
                         "words": [{"start": w.start, "end": w.end, "word": w.word}
                                   for w in (seg.words or [])]})
            if len(segs) % 20 == 0:
                print("[status] transcribed %d segments" % len(segs), flush=True)
        if not segs:
            print("[error] no speech segments; do not invent a transcript.", flush=True)
            continue
        data = {"file": os.path.basename(path),
                "duration_seconds": round(info.duration, 3),
                "language": info.language, "segments": segs}
        with open(os.path.join(workdir, "transcript.json"), "w", encoding="utf-8",
                  newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        print("[status] detected language: %s" % info.language, flush=True)
        print("[done] -> %s" % workdir, flush=True)


if __name__ == "__main__":
    main()
