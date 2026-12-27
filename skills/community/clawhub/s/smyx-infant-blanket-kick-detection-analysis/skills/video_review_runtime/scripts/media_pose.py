"""Sample a local fixed-view clip and expose confident image-plane pose points."""

import argparse
import base64
import io
import json
from pathlib import Path
import subprocess
import sys

from .engine import ReviewError, sample_video
from .measurements import bounded
from .photo_regions import region
from .pose_review import load_model
from .visual_models import mediapipe_image


SAMPLE_INTERVAL = 0.25


def poses(source, model):
    import mediapipe as mp
    from PIL import Image

    vision = mp.tasks.vision
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model), num_poses=2,
    )
    with vision.PoseLandmarker.create_from_options(options) as detector:
        for encoded in source:
            with Image.open(io.BytesIO(base64.b64decode(encoded))) as frame:
                detected = detector.detect(mediapipe_image(frame.convert("RGB"))).pose_landmarks
            yield detected[0] if len(detected) == 1 else None


def visible_point(frame, index):
    if frame is None:
        return None
    point = frame[index]
    if min(point.visibility, point.presence) < 0.65 or not (0 <= point.x <= 1 and 0 <= point.y <= 1):
        return None
    return point.x * 100, point.y * 100


def visible_midpoint(frame, indices):
    a, b = (visible_point(frame, index) for index in indices)
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) if a is not None and b is not None else None


def point_in_region(point, rectangle):
    x, y = point
    left, top, right, bottom = rectangle
    return left <= x <= right and top <= y <= bottom


def run_clip(title, summarize, *, dwell=False, sample_interval=SAMPLE_INTERVAL):
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--region", required=True, type=region)
    parser.add_argument("--consent", action="store_true")
    if dwell:
        parser.add_argument("--min-seconds", type=bounded(0.5, 10), default=1.0)
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected video.")
    try:
        model = load_model(args.model)
        source = sample_video(args.input, frame_limit=round(12 / sample_interval), edge=384,
                              preserve_aspect=False, sample_seconds=sample_interval)
        options = {"min_seconds": args.min_seconds} if dwell else {}
        result = summarize(poses(source, model), region=args.region, **options)
    except (ImportError, OSError, RuntimeError, ValueError, ReviewError, subprocess.TimeoutExpired) as error:
        print(str(error) or "The selected video could not be reviewed.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", "sample_interval_s": sample_interval, **result},
                     ensure_ascii=False, allow_nan=False))
    return 0
