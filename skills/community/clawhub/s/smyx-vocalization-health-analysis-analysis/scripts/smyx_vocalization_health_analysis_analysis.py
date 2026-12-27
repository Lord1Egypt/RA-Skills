"""Summarize the fraction of a barn recording above a selected sound level."""
import argparse
import json
from pathlib import Path
import sys
import wave

from skills.video_review_runtime.scripts.audio_samples import read_windows
from skills.video_review_runtime.scripts.measurements import bounded


def summarize(path, threshold_dbfs, bin_seconds):
    rate, frames, windows = read_windows(path)
    size = bin_seconds * rate
    bins = [[0, -120.0] for _ in range((frames + size - 1) // size)]
    for start, end, level in windows:
        for bucket in range(start // size, (end - 1) // size + 1):
            count = max(0, min(end, (bucket + 1) * size) - max(start, bucket * size))
            if level >= threshold_dbfs:
                bins[bucket][0] += count
            bins[bucket][1] = max(level, bins[bucket][1])
    output = []
    for index, (active, peak) in enumerate(bins):
        start = index * size
        end = min((index + 1) * size, frames)
        output.append({"start_s": start / rate, "end_s": round(end / rate, 4),
                       "above_threshold_pct": round(100 * active / (end - start), 2),
                       "peak_window_rms_dbfs": round(peak, 2)})
    return {"analysis_status": "reviewed", "duration_s": round(frames / rate, 4),
            "bin_count": len(output), "bins": output}


def main():
    parser = argparse.ArgumentParser(description="Review sound-level occupancy in a selected WAV recording.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--consent", action="store_true")
    parser.add_argument("--threshold-dbfs", type=bounded(-100, 0), default=-34)
    parser.add_argument("--bin-seconds", type=bounded(1, 60, int), default=5)
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the recording.")
    try:
        print(json.dumps(summarize(args.input, args.threshold_dbfs, args.bin_seconds), ensure_ascii=False))
    except (OSError, EOFError, ValueError, wave.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-vocalization-health-analysis-analysis", lambda: main()))
