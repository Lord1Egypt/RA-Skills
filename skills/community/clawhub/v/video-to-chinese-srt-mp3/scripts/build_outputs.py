#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build chinese.srt and time-aligned chinese.mp3 from a Chinese transcript."""

import argparse
import asyncio
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# aiohttp reads SSLKEYLOGFILE at import time; a locked/unwritable path breaks edge-tts.
os.environ.pop("SSLKEYLOGFILE", None)

try:
    import edge_tts
except ImportError:
    sys.exit("edge-tts is not installed. Run: python -m pip install edge-tts")


TIME_RE = re.compile(r"^\[([^,]+),([^,]+),\d+\]\s*(.*)$")


def to_ms(ts: str) -> int:
    m, rest = ts.split(":", 1)
    s, ms = rest.split(".", 1)
    return int(m) * 60000 + int(s) * 1000 + int(ms)


def fmt_srt(ms_value: int) -> str:
    h = ms_value // 3600000
    m = (ms_value % 3600000) // 60000
    s = (ms_value % 60000) // 1000
    ms = ms_value % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_transcript(path: Path):
    cues = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = TIME_RE.match(line)
        if not m:
            continue
        start, end, text = to_ms(m.group(1)), to_ms(m.group(2)), m.group(3).strip()
        if text and end > start:
            cues.append({"start": start, "end": end, "text": text})
    if not cues:
        sys.exit("No valid cues found in the Chinese transcript.")
    return cues


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


def atempo_chain(factor: float) -> str:
    parts = []
    while factor < 0.5:
        parts.append("atempo=0.5")
        factor /= 0.5
    while factor > 2.0:
        parts.append("atempo=2.0")
        factor /= 2.0
    parts.append(f"atempo={factor:.6f}")
    return ",".join(parts)


async def synthesize(text: str, path: Path, voice: str, sem: asyncio.Semaphore):
    async with sem:
        communicate = edge_tts.Communicate(text, voice, rate="+0%", volume="+0%")
        await communicate.save(str(path))


async def build(args):
    cues = parse_transcript(Path(args.zh_transcript))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # 1) Write chinese.srt
    srt_lines = []
    for i, cue in enumerate(cues, 1):
        srt_lines.append(
            f"{i}\n{fmt_srt(cue['start'])} --> {fmt_srt(cue['end'])}\n{cue['text']}\n"
        )
    srt_path = outdir / "chinese.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    # 2) Synthesize each cue, then time-stretch and place on the timeline.
    with tempfile.TemporaryDirectory(prefix="zh_tts_") as td:
        tmp = Path(td)
        sem = asyncio.Semaphore(5)
        await asyncio.gather(*[
            synthesize(c["text"], tmp / f"seg_{i:03d}.mp3", args.voice, sem)
            for i, c in enumerate(cues)
        ])

        inputs, filters = [], []
        for i, cue in enumerate(cues):
            seg = tmp / f"seg_{i:03d}.mp3"
            inputs.extend(["-i", str(seg)])
            target = (cue["end"] - cue["start"]) / 1000.0
            factor = probe_duration(seg) / target
            filters.append(
                f"[{i}:a]{atempo_chain(factor)},apad,atrim=0:{target:.3f},"
                f"adelay={cue['start']}[a{i}]"
            )
        labels = "".join(f"[a{i}]" for i in range(len(cues)))
        filters.append(
            f"{labels}amix=inputs={len(cues)}:normalize=0,alimiter=limit=0.95[mix]"
        )

        mp3_path = outdir / "chinese.mp3"
        subprocess.run(
            ["ffmpeg", "-y", *inputs,
             "-filter_complex", ";".join(filters),
             "-map", "[mix]", "-ac", "1", "-ar", "24000",
             "-c:a", "libmp3lame", "-b:a", "128k", str(mp3_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

    print(f"cues={len(cues)} srt={srt_path} mp3={mp3_path}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zh-transcript", required=True,
                   help="UTF-8 text file with Chinese lines in [start,end,speaker] text format")
    p.add_argument("--outdir", required=True, help="Directory for chinese.srt and chinese.mp3")
    p.add_argument("--voice", default="zh-CN-XiaoxiaoNeural",
                   help="edge-tts voice name (default: zh-CN-XiaoxiaoNeural)")
    asyncio.run(build(p.parse_args()))


if __name__ == "__main__":
    main()
