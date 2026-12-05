#!/usr/bin/env python3
"""Write an SRT subtitle file from a LinkDigest read (standard library only).

    python3 linkdigest.py "https://v.douyin.com/VeXgdE_QwTE" --format json | python3 to_srt.py - --out video.srt

Each transcript segment carries its start second `t`; a segment ends where the next one starts
(the last one lasts --last seconds). Segments are cut at speech pauses, not frame-accurate:
fine for notes and bilingual subtitles, nudge in an editor for frame-exact timing.
No network.
"""
from __future__ import annotations

import argparse
import json
import sys


def stamp(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def to_srt(segments: list, last: float = 4.0) -> str:
    rows = [s for s in segments if isinstance(s, dict) and str(s.get("text") or "").strip() and s.get("t") is not None]
    out = []
    for i, s in enumerate(rows):
        start = float(s["t"])
        end = float(rows[i + 1]["t"]) if i + 1 < len(rows) else start + last
        out.append(f"{i + 1}\n{stamp(start)} --> {stamp(max(end, start + 0.5))}\n{str(s['text']).strip()}\n")
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="LinkDigest JSON → SRT 字幕")
    p.add_argument("source", help="linkdigest.py --format json 的输出文件，或 - 表示标准输入")
    p.add_argument("--out", help="写到这个 .srt 文件（不写就打印出来）")
    p.add_argument("--last", type=float, default=4.0, help="最后一段持续几秒（默认 4）")
    a = p.parse_args(argv)
    raw = sys.stdin.read() if a.source == "-" else open(a.source, encoding="utf-8").read()
    d = json.loads(raw)
    segs = d.get("transcript") or []
    if not segs:
        print("this read has no transcript (no speech, or a picture post)", file=sys.stderr)
        return 1
    srt = to_srt(segs, a.last)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(srt)
        print(f"{a.out}: {srt.count(' --> ')} subtitles", file=sys.stderr)
    else:
        sys.stdout.write(srt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
