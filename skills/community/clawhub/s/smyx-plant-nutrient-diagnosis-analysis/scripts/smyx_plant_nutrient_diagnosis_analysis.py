"""Compare visible leaf colors in two explicitly selected image regions."""

import argparse
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

from skills.phone_vision_runtime.scripts.runner import ReviewError, encode_photo


def region(value, parser):
    left, top, right, bottom = value
    if not (0 <= left <= right - 10 <= 90 and 0 <= top <= bottom - 10 <= 90):
        parser.error("Use ordered region boundaries from 0 to 100, each at least 10 percentage points apart.")
    return left, top, right, bottom


def color_fractions(image, boundaries):
    encoded = encode_photo(image, max_edge=640, region=boundaries)
    with Image.open(io.BytesIO(base64.b64decode(encoded))) as source:
        hsv = source.convert("HSV")
        total = hsv.width * hsv.height
        yellow = green = 0
        hues, saturations, values = (channel.tobytes() for channel in hsv.split())
        for hue, saturation, value in zip(hues, saturations, values):
            if saturation < 64 or value < 58:
                continue
            yellow += 20 <= hue <= 44
            green += 45 <= hue <= 115
    return {"yellow_area_fraction": round(yellow / total, 4), "green_area_fraction": round(green / total, 4)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Measure visible leaf edge and center colors.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--edge", type=int, nargs=4, required=True)
    parser.add_argument("--center", type=int, nargs=4, required=True)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args(argv)
    if not args.consent:
        parser.error("Ask for consent to process the selected photo first.")
    edge = region(args.edge, parser)
    center = region(args.center, parser)
    try:
        outer = color_fractions(args.input, edge)
        inner = color_fractions(args.input, center)
    except (OSError, ReviewError) as error:
        print(error if isinstance(error, ReviewError) else "Check the selected image file.", file=sys.stderr)
        return 1
    difference = round(outer["yellow_area_fraction"] - inner["yellow_area_fraction"], 4)
    answer = {"analysis_status": "reviewed", "leaf_edge": {**outer, "region": edge},
              "leaf_center": {**inner, "region": center}, "yellow_fraction_difference": difference,
              "review_zh": "使用同一光线下的叶片近照，避免叶脉以外的背景。原因需要结合养护记录和实测。"}
    print(json.dumps(answer, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-plant-nutrient-diagnosis-analysis", lambda: main()))
