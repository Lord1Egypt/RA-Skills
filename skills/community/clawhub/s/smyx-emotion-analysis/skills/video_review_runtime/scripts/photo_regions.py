"""Measure explicitly selected regions of an approved still image."""

import argparse
import json
from pathlib import Path
import sys

from skills.phone_vision_runtime.scripts.runner import ReviewError, read_photo


def region(value):
    try:
        left, top, right, bottom = map(int, value.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use four integer percentages, left,top,right,bottom.") from error
    if not (0 <= left < right <= 100 and 0 <= top < bottom <= 100):
        raise argparse.ArgumentTypeError("Select a region inside the image.")
    return left, top, right, bottom


def crop(photo, selected):
    left, top, right, bottom = selected
    width, height = photo.size
    patch = photo.crop((width * left // 100, height * top // 100,
                       (width * right + 99) // 100, (height * bottom + 99) // 100))
    if min(patch.size) < 12:
        raise ValueError("Select at least 12 pixels in both directions.")
    return patch


def main(title, inspect, configure=None):
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--input", type=Path, required=True, help="Selected local JPEG, PNG or WebP")
    parser.add_argument("--region", required=True, type=region)
    parser.add_argument("--consent", action="store_true")
    if configure is not None:
        configure(parser)
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected photo.")
    options = vars(args).copy()
    selected_file = options.pop("input")
    selected_region = options.pop("region")
    options.pop("consent")
    try:
        photo = read_photo(selected_file)
        result = inspect(crop(photo, selected_region), photo=photo, selected_region=selected_region, **options)
    except (ImportError, OSError, ReviewError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **result}, ensure_ascii=False, allow_nan=False))
    return 0
