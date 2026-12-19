"""Run the pinned YAMNet sound model over a user-selected WAV recording."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import wave

MODEL_BYTES = 4_126_810
MODEL_SHA256 = "4d8b4a53282dc83ef04e3e7dbc4fbc98082e34e44ed798e16c3a0cdd4c584faf"
SAMPLE_RATE = 16000


def open_local(path, max_bytes):
    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    stream = os.fdopen(os.open(path.resolve(strict=True), flags), "rb")
    info = os.fstat(stream.fileno())
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= max_bytes:
        stream.close()
        raise ValueError("Select a regular file within the allowed size.")
    return stream


def read_pcm(path):
    with open_local(path, 3_000_000) as stream, wave.open(stream, "rb") as audio:
        if audio.getparams()[:3] != (1, 2, SAMPLE_RATE):
            raise ValueError("Use 16-bit mono PCM WAV at 16 kHz.")
        frames = audio.getnframes()
        if not SAMPLE_RATE // 2 <= frames <= 90 * SAMPLE_RATE:
            raise ValueError("Select between 0.5 and 90 seconds of audio.")
        raw = audio.readframes(frames)
        if len(raw) != frames * 2:
            raise ValueError("The recording ended before its declared length.")
    return raw


def model_bytes(path):
    with open_local(path, MODEL_BYTES) as stream:
        data = stream.read(MODEL_BYTES + 1)
    if len(data) != MODEL_BYTES or sha256(data).hexdigest() != MODEL_SHA256:
        raise ValueError("The selected model does not match the documented YAMNet release.")
    return data


def sound_windows(raw, model, categories):
    import mediapipe as mp
    import numpy as np

    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    data = mp.tasks.components.containers.AudioData.create_from_array(samples, sample_rate=SAMPLE_RATE)
    options = mp.tasks.audio.AudioClassifierOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model), max_results=8,
    )
    hits = []
    with mp.tasks.audio.AudioClassifier.create_from_options(options) as detector:
        for window in detector.classify(data):
            start = window.timestamp_ms / 1000
            if start >= len(samples) / SAMPLE_RATE:
                continue
            for category in window.classifications[0].categories:
                label = category.category_name
                if label in categories and category.score >= categories[label]:
                    hits.append({"window_start_s": start, "sound": label, "score": round(category.score, 3)})
    return hits


def summarize(raw, model, categories, detail):
    windows = sound_windows(raw, model, categories)
    duration = len(raw) / 2 / SAMPLE_RATE
    output = {"analysis_status": "reviewed", "audio_duration_s": round(duration, 3),
              "matched_labels": sorted({item["sound"] for item in windows})}
    if detail == "spaced-bouts":
        intervals = []
        for item in windows:
            start = item["window_start_s"]
            if intervals and start <= intervals[-1]["last_mark_s"] + 1.0:
                intervals[-1]["last_mark_s"] = start
                continue
            intervals.append({"first_mark_s": start, "last_mark_s": start})
        output["candidate_bouts"] = intervals
    elif detail == "playback":
        excerpts = []
        for item in windows:
            start = max(0.0, item["window_start_s"] - 0.6)
            end = min(duration, item["window_start_s"] + 1.0)
            if excerpts and start <= excerpts[-1]["end_s"]:
                excerpts[-1]["end_s"] = round(end, 3)
            else:
                excerpts.append({"start_s": round(start, 3), "end_s": round(end, 3)})
        output["playback_excerpts"] = excerpts
    else:
        output["candidate_windows"] = windows
    return output


def main(title, categories, *, detail="windows"):
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--input", type=Path, required=True, help="Selected 16 kHz mono WAV")
    parser.add_argument("--model", type=Path, required=True, help="Local copy of the documented model")
    parser.add_argument("--consent", action="store_true", help="Explicit approval to read the selected audio")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the recording.")
    try:
        raw = read_pcm(args.input)
        model = model_bytes(args.model)
        result = summarize(raw, model, categories, detail)
    except ImportError:
        print("Install the pinned MediaPipe dependency from requirements.txt.", file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError, wave.Error, EOFError) as error:
        print(str(error) or "Could not read the selected WAV file.", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0
