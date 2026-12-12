# -*- coding: utf-8 -*-
"""Cut highlight clips from a local video, driven by a ranges file.

Usage:
  python clip_ranges.py --media <video> --ranges <ranges.json> --out <dir>
      [--pad 0.3] [--crf 20] [--preset medium]

ranges.json format (written by the agent or the user):
  [
    {"start": 12.3, "end": 20.1, "title": "金句一"},
    ...
  ]
Times are seconds (floats). Titles become the output filenames:
  clip_01_<safe-title>.mp4

Video is re-encoded (h264 + AAC in MP4) for frame-accurate cuts.
Fully local via PyAV; console output is ASCII.
"""
import argparse
import io
import json
import os
import re
import sys


def safe_name(title, idx):
    t = re.sub(r"[\\/:*?\"<>|\s]+", "_", (title or "").strip())
    t = t[:40] if t else "clip"
    return "clip_%02d_%s.mp4" % (idx, t)


def cut(media, start, end, out_path, crf, preset):
    import av
    inp = av.open(media)
    v_in = a_in = None
    for s in inp.streams:
        if s.type == "video" and v_in is None:
            v_in = s
        elif s.type == "audio" and a_in is None:
            a_in = s
    if v_in is None:
        raise RuntimeError("no video stream")

    out = av.open(out_path, "w", format="mp4")
    v_out = out.add_stream("libx264", rate=v_in.average_rate)
    v_out.width = v_in.codec_context.width
    v_out.height = v_in.codec_context.height
    v_out.pix_fmt = "yuv420p"
    v_out.options = {"crf": str(crf), "preset": preset}

    a_out = None
    if a_in is not None:
        a_out = out.add_stream("aac", rate=a_in.codec_context.sample_rate)
        try:
            a_out.bit_rate = a_in.codec_context.bit_rate or 128000
        except Exception:
            a_out.bit_rate = 128000

    inp.seek(max(0, int((start - 2.0) * 1000000)))
    end_us = int(end * 1000000)
    start_us = int(start * 1000000)

    for pkt in inp.demux():
        if pkt.dts is None:
            continue
        stream = inp.streams[pkt.stream_index]
        if stream not in (v_in, a_in):
            continue
        if pkt.pts is not None:
            pts_us = int(float(pkt.pts * stream.time_base) * 1000000)
            if pts_us > end_us:
                break
        for frame in pkt.decode():
            if frame.pts is None:
                continue
            t = float(frame.pts * frame.time_base)
            if t > end:
                break
            if t < start - 0.05:
                continue
            target = v_out if stream == v_in else a_out
            if target is None:
                continue
            for p in target.encode(frame):
                out.mux(p)
    for p in v_out.encode(None):
        out.mux(p)
    if a_out is not None:
        for p in a_out.encode(None):
            out.mux(p)
    out.close()
    inp.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--media", required=True)
    ap.add_argument("--ranges", required=True, help="ranges.json: [{start,end,title}]")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pad", type=float, default=0.3, help="padding seconds per side")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--preset", default="medium")
    args = ap.parse_args()

    try:
        import av  # noqa
    except ImportError:
        print("[error] PyAV not installed: python -m pip install av", flush=True)
        sys.exit(2)

    with io.open(args.ranges, encoding="utf-8-sig") as fh:
        ranges = json.load(fh)
    if not ranges:
        print("[error] ranges file is empty; nothing to cut.", flush=True)
        sys.exit(1)

    os.makedirs(args.out, exist_ok=True)
    src = av.open(args.media)
    dur = float(src.duration / 1000000.0) if src.duration else None
    src.close()

    ok, fail = 0, 0
    for i, r in enumerate(ranges, 1):
        start = max(0.0, float(r["start"]) - args.pad)
        end = float(r["end"]) + args.pad
        if dur:
            end = min(end, dur)
        if end - start < 0.5:
            print("[warn] range %d too short (<0.5s), skipped" % i, flush=True)
            fail += 1
            continue
        out_path = os.path.join(args.out, safe_name(r.get("title", ""), i))
        try:
            cut(args.media, start, end, out_path, args.crf, args.preset)
            ok += 1
            print("[done] %s (%.1fs-%.1fs)" % (os.path.basename(out_path), start, end),
                  flush=True)
        except Exception as exc:
            fail += 1
            print("[error] clip %d failed: %s" % (i, exc), flush=True)
            if os.path.exists(out_path):
                try:
                    os.remove(out_path)
                except OSError:
                    pass
    print("[summary] %d clips cut, %d failed -> %s" % (ok, fail, args.out), flush=True)
    if ok == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
