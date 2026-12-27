"""Compare a selected cheek or forehead color patch in two aligned photos."""

from pathlib import Path

from PIL import ImageStat

from skills.phone_vision_runtime.scripts.runner import read_photo
from skills.video_review_runtime.scripts.photo_regions import crop, main, region


def configure(parser):
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--neutral-region", type=region, required=True)


def red_chromaticity(sample, neutral):
    reference = ImageStat.Stat(neutral).median
    if min(reference) < 55 or max(reference) > 220 or max(reference) - min(reference) > 50:
        raise ValueError("Select the same adequately lit matte gray reference in each photo.")
    measured = ImageStat.Stat(sample).median
    if min(measured) < 12 or max(measured) > 240:
        raise ValueError("Select a well-exposed patch without shadows or clipped channels.")
    corrected = [signal / gray for signal, gray in zip(measured, reference)]
    return 100 * corrected[0] / sum(corrected)


def compare(patch, *, photo, selected_region, reference, neutral_region):
    left, top, right, bottom = selected_region
    gray_left, gray_top, gray_right, gray_bottom = neutral_region
    if min(right, gray_right) > max(left, gray_left) and min(bottom, gray_bottom) > max(top, gray_top):
        raise ValueError("Choose distinct areas for the skin patch and gray reference.")
    baseline = read_photo(reference)
    if baseline.size != photo.size:
        raise ValueError("Use aligned photographs with identical image dimensions.")
    before = red_chromaticity(crop(baseline, selected_region), crop(baseline, neutral_region))
    after = red_chromaticity(patch, crop(photo, neutral_region))
    return {"reference_red_pct": round(before, 3), "current_red_pct": round(after, 3),
            "red_change_percentage_points": round(after - before, 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-driver-flushing-sweat-detection-analysis", lambda: main('Selected portrait patch color comparison', compare, configure)))
