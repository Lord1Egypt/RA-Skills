"""Measure relative mouth-corner geometry in a selected portrait."""

import argparse
import json
from math import hypot
from pathlib import Path
import sys

from skills.phone_vision_runtime.scripts.runner import ReviewError, read_photo
from skills.video_review_runtime.scripts.visual_models import mediapipe_image, read_pinned_model


MODEL_SIZE = 3_758_596
MODEL_DIGEST = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"


def measure(photo, model):
    import mediapipe as mp

    photo.thumbnail((768, 768))
    vision = mp.tasks.vision
    options = vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=model),
                                          num_faces=2)
    with vision.FaceLandmarker.create_from_options(options) as detector:
        faces = detector.detect(mediapipe_image(photo)).face_landmarks
    face_count = len(faces)
    if face_count != 1:
        return {"measurement_state": "single_face_required", "detected_faces": face_count}
    face = faces[0]
    width, height = photo.size
    eye_dx = (face[263].x - face[33].x) * width
    eye_dy = (face[263].y - face[33].y) * height
    eye_span = hypot(eye_dx, eye_dy)
    if eye_span < 40 or eye_dx <= 0:
        return {"measurement_state": "frontal_photo_required", "detected_faces": face_count}
    mouth_dx = (face[291].x - face[61].x) * width
    mouth_dy = (face[291].y - face[61].y) * height
    vertical_offset = (eye_dx * mouth_dy - eye_dy * mouth_dx) / eye_span
    return {"measurement_state": "measured", "detected_faces": face_count,
            "mouth_right_offset_pct_of_eye_span": round(100 * vertical_offset / eye_span, 2)}


def main():
    parser = argparse.ArgumentParser(description="Relative portrait geometry")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected photograph.")
    try:
        result = measure(read_photo(args.input), read_pinned_model(args.model, MODEL_SIZE, MODEL_DIGEST))
    except (ImportError, OSError, RuntimeError, ValueError, ReviewError) as error:
        print(str(error) or "Cannot review the selected photograph.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **result}, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-elderly-facial-asymmetry-analysis", lambda: main()))
