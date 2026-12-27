"""Mark candidate scissors in a selected photograph."""

import argparse
import json
from pathlib import Path
import sys

from skills.phone_vision_runtime.scripts.runner import ReviewError, read_photo
from skills.video_review_runtime.scripts.visual_models import mediapipe_image, read_pinned_model

MODEL_SIZE = 13_836_895
MODEL_DIGEST = "40338edf5ec70d43e318b0a716a84d4564cd1802759a7a07170c7e43796dbf58"


def detect(photo, model):
    import mediapipe as mp

    photo.thumbnail((768, 768))
    vision = mp.tasks.vision
    options = vision.ObjectDetectorOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model), max_results=8,
        category_allowlist=["scissors"], score_threshold=0.45,
    )
    matches = []
    with vision.ObjectDetector.create_from_options(options) as detector:
        results = detector.detect(mediapipe_image(photo))
    width, height = photo.size
    for item in results.detections:
        box = item.bounding_box
        coords = (box.origin_x / width, box.origin_y / height, (box.origin_x + box.width) / width,
                  (box.origin_y + box.height) / height)
        matches.append({"label": "scissors", "score": round(item.categories[0].score, 3),
                        "region_pct": [round(min(100.0, max(0.0, value * 100)), 2) for value in coords]})
    return {"candidate_count": len(matches), "candidates": matches}


def main():
    parser = argparse.ArgumentParser(description="Scissors visibility review")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected photograph.")
    try:
        output = detect(read_photo(args.input), read_pinned_model(args.model, MODEL_SIZE, MODEL_DIGEST))
    except (ImportError, OSError, RuntimeError, ValueError, ReviewError) as error:
        print(str(error) or "Cannot review the selected photograph.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **output}, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-child-dangerous-object-detection-analysis", lambda: main()))
