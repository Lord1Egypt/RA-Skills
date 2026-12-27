"""Compare one camera region against an approved reference image."""

from pathlib import Path

from PIL import ImageChops

from skills.phone_vision_runtime.scripts.runner import read_photo
from skills.video_review_runtime.scripts.photo_regions import crop, main


def configure(parser):
    parser.add_argument("--reference", type=Path, required=True)


def fraction_at_least(patch, level):
    return sum(patch.histogram()[level:]) / (patch.width * patch.height)


def inspect(current, *, photo, selected_region, reference):
    previous = read_photo(reference)
    if previous.size != photo.size:
        raise ValueError("Use two images with the same displayed dimensions and camera framing.")
    gray = current.convert("L").resize((128, 128))
    base = crop(previous, selected_region).convert("L").resize((128, 128))
    current_dark = 1 - fraction_at_least(gray, 32)
    reference_dark = 1 - fraction_at_least(base, 32)
    current_bright = fraction_at_least(gray, 240)
    reference_bright = fraction_at_least(base, 240)
    changed = None
    if max(reference_dark, reference_bright) >= 0.65:
        state = "reference_exposure_unusable"
    elif max(current_dark, current_bright) >= 0.65:
        state = "current_exposure_unusable"
    else:
        changed = fraction_at_least(ImageChops.difference(base, gray), 24)
        state = "view_changed" if changed >= 0.15 else "low_change"
    return {"view_comparison": state, "reference_dark_fraction": round(reference_dark, 3),
            "current_dark_fraction": round(current_dark, 3), "reference_bright_fraction": round(reference_bright, 3),
            "current_bright_fraction": round(current_bright, 3),
            "changed_fraction": round(changed, 3) if changed is not None else None}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-infant-suffocation-risk-detection-analysis", lambda: main('Care camera view comparison', inspect, configure)))
