"""Locate above-threshold sound intervals in a local PCM recording."""
import argparse
from array import array
import json
import math
import os
from pathlib import Path
import stat
import sys
import wave


def read_windows(path):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path.resolve(strict=True), flags), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 32 * 1024 * 1024:
            raise ValueError("Choose a local WAV file up to 32 MiB.")
        with wave.open(source, "rb") as wav:
            channels = wav.getnchannels()
            rate = wav.getframerate()
            frames = wav.getnframes()
            if (wav.getsampwidth() != 2 or channels not in (1, 2) or not 8000 <= rate <= 48000
                    or not 0 < frames <= 90 * rate):
                raise ValueError("Use 16-bit PCM mono or stereo at 8–48 kHz, up to 90 seconds.")
            step = max(1, rate // 50)
            windows = []
            for start in range(0, frames, step):
                count = min(step, frames - start)
                raw = wav.readframes(count)
                if len(raw) != count * channels * 2:
                    raise ValueError("The WAV file ended before the declared recording length.")
                samples = array("h", raw)
                if sys.byteorder == "big":
                    samples.byteswap()
                mean_square = sum(value * value for value in samples) / (len(samples) * 32768 ** 2)
                level = 10 * math.log10(mean_square) if mean_square else -120.0
                windows.append((start, start + count, level))
    return rate, frames, windows


def summarize(path, threshold_dbfs, join_gap_ms):
    rate, frames, windows = read_windows(path)
    gap = join_gap_ms * rate / 1000
    segments = []
    active_frames = 0
    for start, end, level in windows:
        if level < threshold_dbfs:
            continue
        active_frames += end - start
        if segments and start - segments[-1][1] <= gap:
            segments[-1][1] = end
        else:
            segments.append([start, end])
    return {"analysis_status": "reviewed", "duration_s": round(frames / rate, 4),
            "peak_window_rms_dbfs": round(max(level for _, _, level in windows), 2),
            "active_duration_s": round(active_frames / rate, 4),
            "segment_count": len(segments),
            "segments": [{"start_s": round(start / rate, 4), "end_s": round(end / rate, 4)}
                         for start, end in segments]}


def main():
    parser = argparse.ArgumentParser(description="Review sound levels and intervals in a selected recording.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--consent", action="store_true")
    parser.add_argument("--threshold-dbfs", type=float, default=-36)
    parser.add_argument("--join-gap-ms", type=int, default=100)
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the recording.")
    if not -100 <= args.threshold_dbfs <= 0 or not 0 <= args.join_gap_ms <= 2000:
        parser.error("Use a threshold between −100 and 0 dBFS and a gap between 0 and 2000 ms.")
    try:
        result = summarize(args.input, args.threshold_dbfs, args.join_gap_ms)
    except (OSError, EOFError, ValueError, wave.Error) as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("pet-vocal-emotion-analysis", lambda: main()))
