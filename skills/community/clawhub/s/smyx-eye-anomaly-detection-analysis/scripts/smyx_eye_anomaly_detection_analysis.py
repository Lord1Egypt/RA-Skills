"""Quantify exposure bands in a selected eye photograph region."""

from skills.video_review_runtime.scripts.photo_regions import main


def inspect(patch, *, photo, selected_region):
    gray = patch.convert("L")
    width, height = gray.size
    bands = []
    for index in range(3):
        band = gray.crop((0, index * height // 3, width, (index + 1) * height // 3))
        histogram = band.histogram()
        pixels = band.width * band.height
        bands.append({"position": ("top", "middle", "bottom")[index],
                      "dark_pct": round(100 * sum(histogram[:33]) / pixels, 2),
                      "very_bright_pct": round(100 * sum(histogram[245:]) / pixels, 2)})
    return {"selected_region_pct": selected_region, "pixel_size": [width, height], "exposure_bands": bands}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-eye-anomaly-detection-analysis", lambda: main('Eye photograph exposure review', inspect)))
