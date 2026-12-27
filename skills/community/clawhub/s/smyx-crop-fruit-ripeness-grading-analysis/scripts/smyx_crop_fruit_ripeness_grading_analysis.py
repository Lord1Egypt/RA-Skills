"""Measure visible color in a user-selected fruit surface."""

import base64
import io
from collections import Counter

from PIL import Image

from skills.video_review_runtime.scripts.engine import main


PROFILE = {"title": "Fruit Surface Color Review", "allow_photo": True, "region": True,
           "photo_edge": 640, "preserve_aspect": False}


def read_colors(payload):
    with Image.open(io.BytesIO(base64.b64decode(payload))) as image:
        pixels = image.convert("HSV")
        counts = Counter()
        hues, saturations, values = (channel.tobytes() for channel in pixels.split())
        for hue, saturation, value in zip(hues, saturations, values):
            if saturation < 70 or value < 55:
                continue
            if hue <= 12 or hue >= 243:
                counts["red"] += 1
            elif 13 <= hue <= 43:
                counts["yellow"] += 1
            elif 44 <= hue <= 111:
                counts["green"] += 1
            else:
                counts["other"] += 1
        measurements = {color: round(counts[color] / (pixels.width * pixels.height), 4)
                        for color in ("red", "yellow", "green", "other")}
        finding = max(("red", "yellow", "green"), key=measurements.get)
        if measurements[finding] < 0.10 or measurements[finding] < measurements["other"]:
            finding = "unclear"
    return {"visible_color": finding, "area_fraction": measurements}


def observe(images):
    return {"analysis_status": "reviewed", "frames_sampled": len(images),
            "observations": [read_colors(image) for image in images],
            "review_zh": "占比来自所选区域。请将果面选在区域中央，并在同样光线下结合品种和拍摄日期复查。"}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-crop-fruit-ripeness-grading-analysis", lambda: main(PROFILE, observer=observe)))
