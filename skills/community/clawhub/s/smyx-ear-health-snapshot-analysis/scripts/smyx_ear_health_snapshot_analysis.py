"""Compare two user-marked regions under the same photograph exposure."""

from PIL import ImageStat

from skills.video_review_runtime.scripts.photo_regions import crop, main, region


def configure(parser):
    parser.add_argument("--reference-region", type=region, required=True)


def inspect(patch, *, photo, selected_region, reference_region):
    reference = crop(photo, reference_region)
    left = ImageStat.Stat(patch.convert("L")).median[0]
    right = ImageStat.Stat(reference.convert("L")).median[0]
    return {"selected_region_pct": selected_region, "reference_region_pct": reference_region,
            "selected_median_luminance": left, "reference_median_luminance": right,
            "luminance_difference": left - right}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-ear-health-snapshot-analysis", lambda: main('Ear close-up tone review', inspect, configure)))
