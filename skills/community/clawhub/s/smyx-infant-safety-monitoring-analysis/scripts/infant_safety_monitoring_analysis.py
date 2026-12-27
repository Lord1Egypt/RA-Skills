"""Mark bear-shaped plush toy candidates in a user-selected crib photo region."""

from pathlib import Path

from skills.video_review_runtime.scripts.photo_regions import main
from skills.video_review_runtime.scripts.visual_models import mediapipe_image, read_pinned_model


MODEL_SIZE = 13_836_895
MODEL_DIGEST = "40338edf5ec70d43e318b0a716a84d4564cd1802759a7a07170c7e43796dbf58"


def in_region(box, region):
    left, top, right, bottom = box
    x_min, y_min, x_max, y_max = region
    area = (right - left) * (bottom - top)
    if area <= 0:
        return False
    overlap = max(0.0, min(right, x_max) - max(left, x_min)) * max(0.0, min(bottom, y_max) - max(top, y_min))
    return overlap >= 0.65 * area


def inspect(patch, *, photo, selected_region, model):
    from PIL import ImageStat
    import mediapipe as mp

    weights = read_pinned_model(model, MODEL_SIZE, MODEL_DIGEST)
    level = ImageStat.Stat(patch.convert("L")).median[0]
    if not 35 <= level <= 245:
        return {"measurement_state": "exposure_insufficient", "candidate_count": 0, "candidates": []}
    photo.thumbnail((768, 768))
    vision = mp.tasks.vision
    options = vision.ObjectDetectorOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=weights), max_results=8,
        category_allowlist=["teddy bear"], score_threshold=0.42,
    )
    try:
        with vision.ObjectDetector.create_from_options(options) as detector:
            detections = detector.detect(mediapipe_image(photo)).detections
    except RuntimeError as error:
        raise ValueError("Object detection could not run on this device.") from error

    matches = []
    for item in detections:
        box = item.bounding_box
        coords = (100 * box.origin_x / photo.width, 100 * box.origin_y / photo.height,
                  100 * (box.origin_x + box.width) / photo.width,
                  100 * (box.origin_y + box.height) / photo.height)
        clipped = tuple(max(0.0, min(100.0, value)) for value in coords)
        if in_region(clipped, selected_region):
            matches.append({"label": "teddy bear", "score": round(item.categories[0].score, 3),
                            "box_pct": [round(value, 2) for value in clipped]})
    return {"measurement_state": "reviewed", "candidate_count": len(matches), "candidates": matches}


def configure(parser):
    parser.add_argument("--model", type=Path, required=True)


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("infant-safety-monitoring-analysis", lambda: main('Selected crib region plush bear review', inspect, configure)))
