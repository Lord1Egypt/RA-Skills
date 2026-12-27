"""Find loud passages relative to the recording's digital full scale."""

from array import array
import argparse
import json
from math import log10
from pathlib import Path
import sys
import wave

from skills.video_review_runtime.scripts.measurements import bounded
from skills.video_review_runtime.scripts.sound_classifier import SAMPLE_RATE, read_pcm

CHUNK = SAMPLE_RATE // 4


def summarize(raw, threshold):
    samples = array("h")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    excerpts = []
    peak = None
    for start in range(0, len(samples), CHUNK):
        block = samples[start:start + CHUNK]
        mean_square = sum(sample * sample for sample in block) / len(block)
        dbfs = 10 * log10(mean_square / 32768 ** 2) if mean_square else None
        if dbfs is None:
            continue
        peak = dbfs if peak is None else max(peak, dbfs)
        if dbfs < threshold:
            continue
        end = min(start + CHUNK, len(samples))
        if excerpts and excerpts[-1][1] == start:
            excerpts[-1][1] = end
        else:
            excerpts.append([start, end])
    return {"audio_duration_s": round(len(samples) / SAMPLE_RATE, 3),
            "peak_block_rms_dbfs": None if peak is None else round(peak, 2),
            "review_excerpts": [{"start_s": round(start / SAMPLE_RATE, 3), "end_s": round(end / SAMPLE_RATE, 3)}
                                for start, end in excerpts]}


def main():
    parser = argparse.ArgumentParser(description="Audio loudness excerpt review")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--threshold-dbfs", required=True, type=bounded(-60, 0))
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the recording.")
    try:
        report = summarize(read_pcm(args.input), args.threshold_dbfs)
    except (OSError, ValueError, wave.Error, EOFError) as error:
        print(str(error) or "Choose a supported PCM WAV recording.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **report}, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-family-conflict-intensity-detect-analysis", lambda: main()))
