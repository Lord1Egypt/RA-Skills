"""Read the visible color of a user-selected disposable absorbent product indicator."""

from skills.video_review_runtime.scripts.photo_regions import main


def review(patch, **_):
    if patch.width > patch.height:
        from PIL.Image import Transpose

        patch = patch.transpose(Transpose.ROTATE_90)
    if patch.height < patch.width * 2:
        raise ValueError("Select a narrow rectangle along the visible indicator strip.")
    photo = patch.resize((36, 120)).convert("HSV")
    pixels = photo.load()
    colors = {"yellow": 0, "blue": 0}
    for y in range(photo.height):
        yellow = blue = 0
        for x in range(photo.width):
            hue, saturation, light = pixels[x, y]
            if saturation < 33 or light < 60:
                continue
            yellow += 21 <= hue <= 53
            blue += 113 <= hue <= 180
        colors["yellow"] += yellow >= 4 and yellow >= 2 * blue
        colors["blue"] += blue >= 4 and blue >= 2 * yellow
    coverage = {key: round(value * 100 / photo.height, 1) for key, value in colors.items()}
    lead = max(coverage, key=coverage.get)
    other = "blue" if lead == "yellow" else "yellow"
    status = "color_inconclusive"
    if coverage[lead] >= 58 and coverage[other] <= 18:
        status = lead + "_observed"
    return {"indicator_color": status, "line_color_coverage_pct": coverage}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("incontinence-alert-analysis", lambda: main('Color-change indicator strip review', review)))
