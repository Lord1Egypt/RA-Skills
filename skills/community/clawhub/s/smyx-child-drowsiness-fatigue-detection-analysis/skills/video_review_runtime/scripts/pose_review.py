"""Measure visible torso geometry against a user-marked floor reference."""
import argparse
import base64
from hashlib import sha256
import io
import json
from math import atan2, degrees, hypot
import os
from pathlib import Path
import stat
import subprocess
import sys

from .engine import ReviewError, sample_video
from .measurements import bounded

MODEL_BYTES = 5_777_746
MODEL_SHA256 = "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a"
SAMPLE_INTERVAL = 0.25
FRAME_LIMIT = 48
PERSON_KEYPOINTS = (11, 12, 23, 24)


def load_model(path):
    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path.resolve(strict=True), flags), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != MODEL_BYTES:
            raise ValueError("Select the documented Pose Landmarker Lite model.")
        data = source.read(MODEL_BYTES + 1)
    if len(data) != MODEL_BYTES or sha256(data).hexdigest() != MODEL_SHA256:
        raise ValueError("The Pose Landmarker Lite model checksum does not match.")
    return data


def jpeg_or_png(path):
    from PIL import Image, ImageOps
    from skills.phone_vision_runtime.scripts.runner import encode_photo

    encoded = encode_photo(path, max_edge=640)
    raw = base64.b64decode(encoded)
    with Image.open(io.BytesIO(raw)) as image:
        frame = ImageOps.pad(image.convert("RGB"), (320, 320), color="black")
        with io.BytesIO() as buffer:
            frame.save(buffer, format="JPEG", quality=85)
            return base64.b64encode(buffer.getvalue()).decode("ascii")


def posture(pose_landmarks, floor):
    if not pose_landmarks:
        return None
    landmarks = pose_landmarks[0]
    joints = [landmarks[i] for i in PERSON_KEYPOINTS]
    if any(min(point.visibility, point.presence) < 0.6 for point in joints):
        return None
    left_shoulder, right_shoulder, left_hip, right_hip = joints
    shoulders = ((left_shoulder.x + right_shoulder.x) / 2, (left_shoulder.y + right_shoulder.y) / 2)
    hips = ((left_hip.x + right_hip.x) / 2, (left_hip.y + right_hip.y) / 2)
    rise, run = abs(shoulders[1] - hips[1]), abs(shoulders[0] - hips[0])
    if hypot(rise, run) < 0.045:
        return None
    angle = degrees(atan2(rise, run))
    midpoint = (shoulders[1] + hips[1]) / 2
    return {"torso_angle_deg": round(angle, 2), "torso_y_pct": round(midpoint * 100, 2),
            "near_floor": floor - 0.15 <= midpoint <= floor + 0.10}


def frames_as_postures(encoded_frames, model, floor):
    import mediapipe as mp
    import numpy as np
    from PIL import Image

    vision = mp.tasks.vision
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model), num_poses=1,
    )
    with vision.PoseLandmarker.create_from_options(options) as detector:
        for encoded in encoded_frames:
            with Image.open(io.BytesIO(base64.b64decode(encoded))) as frame:
                pixels = np.asarray(frame.convert("RGB"))
            result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=pixels))
            yield posture(result.pose_landmarks, floor)


def reviewed_clip(frames):
    candidates = []
    postures = []
    for index, visible in enumerate(frames):
        timestamp = index * SAMPLE_INTERVAL
        if visible is not None:
            recent = postures[max(0, index - 5):index]
            prior = [p for p in recent if p and p["torso_angle_deg"] >= 48]
            near_floor = visible["near_floor"] and visible["torso_angle_deg"] < 35
            if near_floor and prior and visible["torso_y_pct"] - min(p["torso_y_pct"] for p in prior) >= 11:
                if not candidates or timestamp - candidates[-1] > 1:
                    candidates.append(timestamp)
        postures.append(None if visible is None else {"elapsed_s": timestamp, **visible})
    return {"samples": len(postures), "visible_samples": sum(row is not None for row in postures),
            "candidate_times_s": candidates, "sample_interval_s": SAMPLE_INTERVAL,
            "sampled_positions": [row for row in postures if row is not None]}


def main(*, video, summarize_clip=reviewed_clip):
    parser = argparse.ArgumentParser(description="Candidate floor-level torso position and motion review")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--floor-y-percent", required=True, type=bounded(25, 100))
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected media.")
    try:
        if video:
            source = sample_video(args.input, frame_limit=FRAME_LIMIT, edge=320, sample_seconds=SAMPLE_INTERVAL)
        else:
            source = [jpeg_or_png(args.input)]
        frames = frames_as_postures(source, load_model(args.model), args.floor_y_percent / 100)
        if video:
            output = summarize_clip(frames)
        else:
            frame = next(frames)
            output = {"visible_torso": frame, "horizontal_near_floor":
                      None if frame is None else frame["near_floor"] and frame["torso_angle_deg"] < 35}
    except (ImportError, OSError, RuntimeError, ValueError, ReviewError, subprocess.TimeoutExpired) as error:
        print(str(error) or "Cannot review the supplied media and model.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **output}, ensure_ascii=False, allow_nan=False))
    return 0
