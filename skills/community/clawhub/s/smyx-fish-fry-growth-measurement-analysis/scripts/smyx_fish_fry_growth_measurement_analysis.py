"""Measure a straight fish length from marked points and an in-plane scale."""

import argparse
import json
import math
import sys
from pathlib import Path

from skills.phone_vision_runtime.scripts.runner import ReviewError, encode_photo
from skills.video_review_runtime.scripts.measure import decoded_rgb


def distance(bounds, width, height):
    x1, y1, x2, y2 = bounds
    return math.hypot((x2 - x1) * width / 100, (y2 - y1) * height / 100)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Calculate calibrated length from a selected fish photo.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--fish", type=float, nargs=4, required=True, metavar=("X1", "Y1", "X2", "Y2"))
    parser.add_argument("--reference", type=float, nargs=4, required=True, metavar=("X1", "Y1", "X2", "Y2"))
    parser.add_argument("--reference-mm", type=float, required=True)
    parser.add_argument("--previous-mm", type=float)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args(argv)
    if not args.consent:
        parser.error("Confirm explicit approval to read the selected photo.")
    values = [args.reference_mm]
    if args.previous_mm is not None:
        values.append(args.previous_mm)
    if not all(math.isfinite(value) and value > 0 for value in values):
        parser.error("Enter positive finite lengths in millimetres.")
    for coords in (args.fish, args.reference):
        if not all(0 <= coordinate <= 100 for coordinate in coords) or coords[:2] == coords[2:]:
            parser.error("Mark two distinct points using image percentages from 0 to 100.")
    try:
        with decoded_rgb(encode_photo(args.input)) as photo:
            width, height = photo.size
    except (ReviewError, OSError) as error:
        print(error if isinstance(error, ReviewError) else "Check the selected fish photo.", file=sys.stderr)
        return 1
    reference_pixels = distance(args.reference, width, height)
    if reference_pixels < 1:
        parser.error("Mark a reference segment spanning at least one pixel.")
    length = distance(args.fish, width, height) * (args.reference_mm / reference_pixels)
    if not math.isfinite(length):
        parser.error("Use a longer marked reference segment or check the scale value.")
    report = {"analysis_status": "reviewed", "length_mm": round(length, 2),
              "change_mm": round(length - args.previous_mm, 2) if args.previous_mm is not None else None,
              "review_zh": "标尺和鱼体需位于同一成像平面。测量为两标记点之间的直线距离。"}
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-fish-fry-growth-measurement-analysis", lambda: main()))
