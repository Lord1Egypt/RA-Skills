"""Measure color in a selected photo region using a neutral reference."""

from PIL import ImageStat

from skills.video_review_runtime.scripts.photo_regions import crop, main, region


def configure(parser):
    parser.add_argument("--neutral-region", required=True, type=region)


def inspect(patch, *, photo, selected_region, neutral_region):
    white = crop(photo, neutral_region)
    reference = ImageStat.Stat(white).median
    if any(value < 40 or value > 235 for value in reference) or max(reference) - min(reference) > 48:
        raise ValueError("Select a neutral gray reference region under the same lighting.")
    measured = ImageStat.Stat(patch).median
    mean_ref = sum(reference) / 3
    adjusted = [min(255, round(signal * mean_ref / level)) for signal, level in zip(measured, reference)]
    return {"region_pct": selected_region, "reference_pct": neutral_region,
            "raw_median_rgb": measured, "reference_median_rgb": reference, "relative_median_rgb": adjusted}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-infant-stool-color-abnormality-analysis", lambda: main('Photograph color reference review', inspect, configure)))
