"""Find supported brief eyelid-closure candidates in selected video frames."""

import argparse
import base64
import io
import json
from math import hypot
from pathlib import Path
import subprocess
import sys

from PIL import Image

from skills.video_review_runtime.scripts.engine import ReviewError, sample_video
from skills.video_review_runtime.scripts.visual_models import mediapipe_image, read_pinned_model


MODEL_BYTES = 3_758_596
MODEL_SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"
FRAME_INTERVAL = 1 / 15
FRAME_LIMIT = 150
EDGE = 384
EYES = ((33, 133, 159, 145), (362, 263, 386, 374))


def eye_apertures(landmarks, width, height):
    result = []
    for left, right, upper, lower in EYES:
        corners = (landmarks[left], landmarks[right])
        lids = (landmarks[upper], landmarks[lower])
        horizontal_span = hypot((corners[0].x - corners[1].x) * width,
                                (corners[0].y - corners[1].y) * height)
        if horizontal_span < 13:
            return None
        vertical_span = hypot((lids[0].x - lids[1].x) * width, (lids[0].y - lids[1].y) * height)
        result.append(vertical_span / horizontal_span)
    return tuple(result)


def measure(frames, model):
    import mediapipe as mp

    vision = mp.tasks.vision
    options = vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=model),
                                          num_faces=2)
    measurements = []
    with vision.FaceLandmarker.create_from_options(options) as detector:
        for encoded in frames:
            with Image.open(io.BytesIO(base64.b64decode(encoded))) as frame:
                faces = detector.detect(mediapipe_image(frame.convert("RGB"))).face_landmarks
                value = eye_apertures(faces[0], frame.width, frame.height) if len(faces) == 1 else None
            measurements.append(value)
    return measurements


def analyze(samples):
    available = [sample for sample in samples if sample is not None]
    result = {"frames_sampled": len(samples), "visible_frames": len(available), "sample_hz": 15,
              "candidate_count": 0, "blink_candidates": []}
    if len(available) < 12:
        return {**result, "measurement_state": "eye_visibility_insufficient"}
    levels = [sorted(eye)[len(available) * 3 // 4] for eye in zip(*available)]
    if min(levels) < 0.12:
        return {**result, "measurement_state": "open_reference_insufficient"}

    last_open = None
    closed_at = None
    candidates = []
    for index, sample in enumerate(samples):
        if sample is None:
            last_open = closed_at = None
            continue
        ratios = [aperture / level for aperture, level in zip(sample, levels)]
        if min(ratios) >= 0.69:
            if closed_at is not None and 1 <= index - closed_at <= 7:
                candidates.append({"closure_sample_s": round(closed_at * FRAME_INTERVAL, 3),
                                   "reopened_sample_s": round(index * FRAME_INTERVAL, 3)})
            last_open = index
            closed_at = None
        elif max(ratios) <= 0.47 and closed_at is None and last_open is not None and index - last_open <= 4:
            closed_at = index
        elif closed_at is not None and index - closed_at > 7:
            closed_at = last_open = None
    return {**result, "measurement_state": "reviewed", "candidate_count": len(candidates),
            "blink_candidates": candidates}


def main():
    parser = argparse.ArgumentParser(description="Visible eyelid movement video review")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected video.")
    try:
        model = read_pinned_model(args.model, MODEL_BYTES, MODEL_SHA256)
        frames = sample_video(args.input, frame_limit=FRAME_LIMIT, edge=EDGE, sample_seconds=FRAME_INTERVAL)
        observed = analyze(measure(frames, model))
    except (ImportError, OSError, RuntimeError, ValueError, ReviewError, subprocess.TimeoutExpired) as error:
        print(str(error) or "The selected clip could not be reviewed.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **observed}, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-adult-facial-fatigue-stress-index-analysis", lambda: main()))
