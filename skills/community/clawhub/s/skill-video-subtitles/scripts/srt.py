# -*- coding: utf-8 -*-
"""Generate SRT subtitle files from local media with faster-whisper (fully local).

Usage:
  python srt.py --media <file> [--file2 ...] --out-dir <dir> [--model small]
                [--language auto] [--max-chars 42]
  python srt.py --from-transcript <dir>/transcript.json --out <file.srt>
                [--max-chars 42]

- With --media: transcribes locally, writes one SRT per media file into --out-dir
  (same basename).
- With --from-transcript: reuses an existing transcript.json (no ASR run).

SRT is written as UTF-8 with BOM for maximum player compatibility.
All console output is ASCII.
"""
import argparse
import io
import json
import os
import sys


def fmt_ts(seconds):
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def build_cues(segments, max_chars):
    """Split segments into short cues, preferring word timestamps."""
    cues = []
    for seg in segments:
        words = seg.get("words") or []
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        if words and len(words) >= 2:
            cur_words, cur_start = [], words[0]["start"]
            for i, w in enumerate(words):
                cur_words.append(w["word"])
                cur_text = "".join(cur_words).strip() if any(
                    "\u4e00" <= c <= "\u9fff" for c in "".join(cur_words)) else " ".join(
                    x.strip() for x in cur_words if x.strip())
                limit_hit = len(cur_text) >= max_chars
                last = i == len(words) - 1
                gap = (not last) and (words[i + 1]["start"] - w["end"] > 1.0)
                if limit_hit or last or gap:
                    cues.append({"start": cur_start, "end": w["end"],
                                 "text": cur_text})
                    cur_words, cur_start = [], w["end"]
        else:
            # no word timestamps: split proportionally on length
            start, end = seg["start"], seg["end"]
            dur = max(end - start, 0.01)
            if len(text) <= max_chars:
                cues.append({"start": start, "end": end, "text": text})
            else:
                n = max(1, -(-len(text) // max_chars))
                step = dur / n
                for k in range(n):
                    chunk = text[k * max_chars:(k + 1) * max_chars].strip()
                    if chunk:
                        cues.append({"start": start + k * step,
                                     "end": start + (k + 1) * step, "text": chunk})
    # enforce monotonic, clamp zero/negative durations
    fixed = []
    prev_end = 0.0
    for c in cues:
        start = max(c["start"], prev_end)
        end = max(c["end"], start + 0.2)
        fixed.append({"start": start, "end": end, "text": c["text"]})
        prev_end = end
    return fixed


def write_srt(cues, path):
    with io.open(path, "w", encoding="utf-8-sig", newline="\r\n") as fh:
        for i, c in enumerate(cues, 1):
            fh.write("%d\n%s --> %s\n%s\n\n" % (i, fmt_ts(c["start"]), fmt_ts(c["end"]),
                                                c["text"]))


def transcribe_media(paths, model_name, language, device, compute_type):
    from faster_whisper import WhisperModel
    print("[status] loading ASR model: %s" % model_name, flush=True)
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    print("[status] model loaded", flush=True)
    lang = None if language.strip().lower() in ("", "auto") else language.strip()
    results = []
    for path in paths:
        path = path.strip().strip('"')
        if not os.path.isfile(path):
            print("[error] not a file: %s" % path, flush=True)
            continue
        print("[status] transcribing: %s" % os.path.basename(path), flush=True)
        segments, info = model.transcribe(path, language=lang, vad_filter=True,
                                          word_timestamps=True)
        segs = []
        for seg in segments:
            segs.append({
                "start": round(seg.start, 3), "end": round(seg.end, 3),
                "text": (seg.text or "").strip(),
                "words": [{"start": w.start, "end": w.end, "word": w.word}
                          for w in (seg.words or [])],
            })
            if len(segs) % 20 == 0:
                print("[status] transcribed %d segments" % len(segs), flush=True)
        if not segs:
            print("[error] no speech detected in %s; not writing an SRT."
                  % os.path.basename(path), flush=True)
            continue
        results.append({"media": path, "duration": info.duration, "segments": segs})
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--media", nargs="*", default=[])
    ap.add_argument("--from-transcript", help="existing transcript.json to reuse")
    ap.add_argument("--out-dir", help="directory for generated SRT (media mode)")
    ap.add_argument("--out", help="explicit SRT path (from-transcript mode)")
    ap.add_argument("--model", default="small")
    ap.add_argument("--language", default="auto")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--compute-type", default="int8")
    ap.add_argument("--max-chars", type=int, default=42)
    args = ap.parse_args()

    if args.from_transcript:
        with io.open(args.from_transcript, encoding="utf-8-sig") as fh:
            data = json.load(fh)
        cues = build_cues(data.get("segments", []), args.max_chars)
        out = args.out or os.path.splitext(args.from_transcript)[0] + ".srt"
        write_srt(cues, out)
        print("[done] %d cues -> %s" % (len(cues), out), flush=True)
        return

    if not args.media:
        print("[error] provide --media or --from-transcript", flush=True)
        sys.exit(2)
    if not args.out_dir:
        print("[error] media mode requires --out-dir", flush=True)
        sys.exit(2)
    os.makedirs(args.out_dir, exist_ok=True)
    results = transcribe_media(args.media, args.model, args.language, args.device,
                               args.compute_type)
    for r in results:
        base = os.path.splitext(os.path.basename(r["media"]))[0]
        out = os.path.join(args.out_dir, base + ".srt")
        cues = build_cues(r["segments"], args.max_chars)
        write_srt(cues, out)
        print("[done] %d cues -> %s" % (len(cues), out), flush=True)


if __name__ == "__main__":
    main()
