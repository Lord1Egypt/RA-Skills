"""Compare a fixed surface with an approved reference photograph."""

from pathlib import Path

from PIL import ImageChops, ImageStat

from skills.phone_vision_runtime.scripts.runner import read_photo
from skills.video_review_runtime.scripts.measurements import bounded
from skills.video_review_runtime.scripts.photo_regions import crop, main


def configure(parser):
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--min-darkening", required=True, type=bounded(1, 254, int))
    parser.add_argument("--area-threshold-pct", required=True, type=bounded(0.1, 100))


def surrounding_median(photo, patch):
    total = photo.width * photo.height
    background = total - patch.width * patch.height
    if background < total / 10:
        raise ValueError("Leave at least 10 percent outside the selected area for a lighting comparison.")
    whole = photo.convert("L").histogram()
    inside = patch.histogram()
    return ImageStat.Stat([full - part for full, part in zip(whole, inside)]).median[0]


def inspect(patch, *, photo, selected_region, reference, min_darkening, area_threshold_pct):
    baseline = read_photo(reference)
    if photo.size != baseline.size:
        raise ValueError("Use photographs of the same size from the same fixed view.")
    reference_patch = crop(baseline, selected_region).convert("L")
    current_patch = patch.convert("L")
    current_median = surrounding_median(photo, current_patch)
    reference_median = surrounding_median(baseline, reference_patch)
    shift = current_median - reference_median
    if abs(shift) > 20:
        return {"observation": "check_lighting", "luminance_shift": shift, "new_dark_area_pct": None,
                "review_requested": False}
    darkness = ImageChops.subtract(reference_patch, current_patch, offset=shift)
    histogram = darkness.histogram()
    area = 100 * sum(histogram[min_darkening:]) / (patch.width * patch.height)
    return {"observation": "surface_compared", "luminance_shift": shift,
            "new_dark_area_pct": round(area, 2), "review_requested": area >= area_threshold_pct}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-poop-clean-trigger-analysis", lambda: main('Surface change and cleaning review', inspect, configure)))
