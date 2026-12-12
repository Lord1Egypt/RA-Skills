# -*- coding: utf-8 -*-
"""Cut one audio clip per sentence from local media, driven by transcript.json.

Usage:
  python make_drills.py --transcript <dir>/transcript.json --media <原文件> --out <dir>
      [--pad 0.15] [--bitrate 96k]

Writes:
  <out>/sentences.json            [{"idx","start","end","text","clip"}]
  <out>/audio_clips/sentence_0001.mp3 ...
  <out>/精听逐句.md               scaffold with original sentences + clip refs
                                  (translations to be filled by the agent)

Uses PyAV for decoding/encoding — fully local, no network.
"""
import argparse
import io
import json
import os
import sys


def fmt(sec):
    m = int(sec // 60)
    s = sec - m * 60
    return "%02d:%04.1f" % (m, s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--media", required=True, help="original local media file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pad", type=float, default=0.15, help="padding seconds per side")
    ap.add_argument("--bitrate", type=int, default=96000, help="mp3 bitrate in bps")
    args = ap.parse_args()

    try:
        import av
    except ImportError:
        print("[error] PyAV not installed: python -m pip install av", flush=True)
        sys.exit(2)

    with io.open(args.transcript, encoding="utf-8-sig") as fh:
        data = json.load(fh)
    segments = data.get("segments") or []
    if not segments:
        print("[error] transcript has no segments; nothing to do.", flush=True)
        sys.exit(1)

    clips_dir = os.path.join(args.out, "audio_clips")
    os.makedirs(clips_dir, exist_ok=True)

    src = av.open(args.media)
    dur = float(src.duration / 1000000.0) if src.duration else 1e9

    out_meta = []
    md_lines = []
    idx = 0
    for seg in segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        idx += 1
        start = max(0.0, float(seg["start"]) - args.pad)
        end = min(dur, float(seg["end"]) + args.pad)
        if end - start < 0.3:
            end = min(dur, start + 0.3)
        name = "sentence_%04d.mp3" % idx
        out_path = os.path.join(clips_dir, name)
        ok = True
        try:
            inp = av.open(args.media)
            out = av.open(out_path, "w", format="mp3")
            astream = None
            for s in inp.streams:
                if s.type == "audio":
                    astream = s
                    break
            if astream is None:
                raise RuntimeError("no audio stream in media")
            oastream = out.add_stream("mp3", rate=astream.codec_context.sample_rate or 44100)
            oastream.bit_rate = int(args.bitrate)
            inp.seek(max(0, int((start - 2.0) * 1000000)))
            got_end = False
            for pkt in inp.demux(astream):
                for frame in pkt.decode():
                    if frame.pts is None:
                        continue
                    t = float(frame.pts * frame.time_base)
                    if t >= end:
                        got_end = True
                        break
                    if t < start - 0.05:
                        continue
                    for p in oastream.encode(frame):
                        out.mux(p)
                if got_end:
                    break
            for p in oastream.encode(None):
                out.mux(p)
            out.close()
            inp.close()
        except Exception as exc:
            ok = False
            print("[warn] clip failed for sentence %d: %s" % (idx, exc), flush=True)
        entry = {"idx": idx, "start": seg["start"], "end": seg["end"], "text": text,
                 "clip": name if ok else None}
        out_meta.append(entry)
        md_lines.append("[%s] %s  " % (fmt(float(seg["start"])), text))
        md_lines.append(("→ audio_clips/%s" % name) if ok else "→ [切片失败]")
        md_lines.append("（中文翻译：）\n")

    with io.open(os.path.join(args.out, "sentences.json"), "w", encoding="utf-8",
                 newline="\n") as fh:
        json.dump({"file": data.get("file"), "language": data.get("language"),
                   "sentences": out_meta}, fh, ensure_ascii=False, indent=2)
    with io.open(os.path.join(args.out, "精听逐句.md"), "w", encoding="utf-8-sig",
                 newline="\n") as fh:
        fh.write("# 精听逐句（原文 + 切片索引）\n\n")
        fh.write("\n".join(md_lines))

    n_ok = sum(1 for e in out_meta if e["clip"])
    print("[done] %d sentences, %d clips -> %s" % (len(out_meta), n_ok, clips_dir),
          flush=True)


if __name__ == "__main__":
    main()
