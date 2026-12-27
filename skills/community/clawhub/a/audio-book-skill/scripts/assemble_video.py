#!/usr/bin/env python3
"""
assemble_video.py — OPTIONAL: combine a narration MP3 with a single still
image into an MP4 whose duration matches the audio.

This is a convenience step, not part of the core manuscript-to-MP3
workflow. It produces a static-image "audiogram"-style video (one still +
audio), commonly used for long-form narration uploads.

Usage:
    python3 assemble_video.py --audio narration.mp3 --image still.jpg \
        --output video.mp4

Options:
    --pad-color HEX   Letterbox/pad fill color (default 000000 = black).
                      Use a warm value like FFF8E7 for aged-paper looks.
    --width / --height   Target frame size (default 1920x1080).
    --fps INT         Frame rate (default 24).
    --overwrite       Allow replacing an existing --output file. Default:
                      refuse. Never allows replacing --audio or --image.

Output safety (1.1.1): before ffmpeg runs, --output is resolved and compared
with --audio and --image, including through symlinks and hard links
(os.path.samefile). A collision, or an --output that is itself a symlink,
stops the run with exit 2. An existing --output is not replaced unless
--overwrite is passed. ffmpeg runs with -n (never overwrite) unless
--overwrite is passed.

Verification is run automatically: stream layout (ffprobe must report
exactly one H.264 video stream and one AAC audio stream), audio/video
duration delta, faststart atom position, and a full decode pass. Exit
non-zero if any check fails.
"""

import argparse
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def _same_file(a: Path, b: Path) -> bool:
    """True if a and b are the same path after resolving symlinks, or the
    same existing file (hard links included)."""
    try:
        if a.resolve() == b.resolve():
            return True
    except (OSError, RuntimeError):
        pass
    try:
        if os.path.lexists(a) and os.path.lexists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return False


def check_output_safety(audio: Path, image: Path, out: Path, overwrite: bool) -> list:
    """Return refusal messages (empty = safe to write --output)."""
    problems = []
    if out.is_symlink():
        problems.append(f"--output is a symlink, refusing to write through it: {out}")
    for label, src in (("--audio", audio), ("--image", image)):
        if _same_file(out, src):
            problems.append(f"--output would overwrite the {label} input: {out} -> {src}")
    if problems:
        return problems  # never offer --overwrite for an input collision
    if out.exists() and not overwrite:
        problems.append(f"--output already exists: {out}. Choose a new name, or "
                        "pass --overwrite only after the user confirms replacing it.")
    return problems


def build(audio: Path, image: Path, out: Path, pad: str, w: int, h: int, fps: int,
          overwrite: bool = False):
    vf = (f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
          f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x{pad},setsar=1,fps={fps}[v]")
    # -n: ffmpeg never overwrites an existing output (second guard behind the
    # existence check in main). -y is used only when --overwrite was passed
    # after the user confirmed replacing the existing file.
    cmd = [
        "ffmpeg", "-y" if overwrite else "-n",
        "-loop", "1", "-i", str(image),
        "-i", str(audio),
        "-filter_complex", vf,
        "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "256k",
        "-shortest", "-movflags", "+faststart",
        str(out),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def faststart_ok(path: Path) -> bool:
    order = []
    with open(path, "rb") as f:
        f.seek(0, 2); size = f.tell(); f.seek(0); pos = 0
        while pos < size:
            f.seek(pos); head = f.read(8)
            if len(head) < 8:
                break
            s, t = struct.unpack(">I4s", head)
            order.append(t.decode("latin1", "replace"))
            if s == 1:
                f.seek(pos + 8); s = struct.unpack(">Q", f.read(8))[0]
            if s == 0:
                break
            pos += s
    return "moov" in order and "mdat" in order and order.index("moov") < order.index("mdat")


EXPECTED_STREAMS = [("video", "h264"), ("audio", "aac")]


def stream_layout(path: Path) -> tuple:
    """Inspect the finished MP4 with ffprobe and check its stream layout.

    Expected layout: exactly two streams, one H.264 video stream and one AAC
    audio stream (what build() maps and encodes). Returns (ok, description).
    """
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=False,
    )
    if r.returncode != 0:
        return False, f"ffprobe failed: {r.stderr.strip()[:200]}"
    try:
        streams = json.loads(r.stdout).get("streams", [])
    except ValueError:
        return False, "ffprobe returned unreadable JSON"
    found = sorted((s.get("codec_type"), s.get("codec_name")) for s in streams)
    ok = found == sorted(EXPECTED_STREAMS)
    desc = ", ".join(f"{t}:{c}" for t, c in found) or "no streams"
    return ok, desc


def full_decode_ok(path: Path) -> bool:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
                       capture_output=True, text=True, check=False)
    return r.returncode == 0 and not r.stderr.strip()


def main():
    ap = argparse.ArgumentParser(description="Assemble still + audio into MP4.")
    ap.add_argument("--audio", type=Path, required=True)
    ap.add_argument("--image", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--pad-color", default="000000")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--overwrite", action="store_true",
                    help="Allow replacing an existing --output file. Never "
                         "allows replacing --audio or --image.")
    args = ap.parse_args()

    if not re.fullmatch(r"[0-9A-Fa-f]{6}", args.pad_color):
        ap.error("--pad-color must be exactly 6 hex characters, e.g. 000000")
    if not (16 <= args.width <= 7680 and 16 <= args.height <= 4320):
        ap.error("--width/--height out of range")
    if not (1 <= args.fps <= 120):
        ap.error("--fps out of range")

    for p in (args.audio, args.image):
        if not p.is_file():
            ap.error(f"not found: {p}")

    problems = check_output_safety(args.audio, args.image, args.output,
                                   args.overwrite)
    if problems:
        for msg in problems:
            print(f"[refused] {msg}", file=sys.stderr)
        sys.exit(2)

    try:
        build(args.audio, args.image, args.output, args.pad_color,
              args.width, args.height, args.fps, overwrite=args.overwrite)
    except subprocess.CalledProcessError as e:
        detail = (e.stderr or "").strip().splitlines()[-1:] or [""]
        print(f"[error] ffmpeg failed (exit {e.returncode}): {detail[0]}",
              file=sys.stderr)
        sys.exit(1)

    a_dur = probe_duration(args.audio)
    v_dur = probe_duration(args.output)
    delta = abs(a_dur - v_dur)
    fs = faststart_ok(args.output)
    dec = full_decode_ok(args.output)
    layout_ok, layout_desc = stream_layout(args.output)

    print(f"[assemble] {args.output.name}")
    print(f"  audio={a_dur:.2f}s video={v_dur:.2f}s delta={delta:.2f}s "
          f"(tolerance 2.0s)")
    print(f"  streams={layout_desc} (expected video:h264, audio:aac) "
          f"layout={'OK' if layout_ok else 'FAIL'}")
    print(f"  faststart={'OK' if fs else 'FAIL'} decode={'OK' if dec else 'FAIL'}")

    if delta > 2.0 or not fs or not dec or not layout_ok:
        print("[error] verification failed", file=sys.stderr)
        sys.exit(1)
    print("[done] verification passed")


if __name__ == "__main__":
    main()
