"""Measure a visually distinct colored cover marker in fixed-camera frames."""
import argparse
import json
from math import dist
from pathlib import Path
import subprocess
import sys

from .engine import ReviewError, sample_video
from .measure import decoded_rgb
from .measurements import bounded

CHANNELS = ("red", "green", "blue")


def box(text):
    try:
        left, top, right, bottom = (int(value) for value in text.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use four whole percentages separated by commas.") from error
    if not 0 <= left < right <= 100 or not 0 <= top < bottom <= 100 or min(right-left, bottom-top) < 10:
        raise argparse.ArgumentTypeError("Use an in-frame rectangle at least 10 percentage points across.")
    return left, top, right, bottom


def marker(frame, channel):
    with decoded_rgb(frame) as image:
        bands = [component.tobytes() for component in image.split()]
        total = image.width * image.height
        others = [i for i in range(3) if i != channel]
        count = sum_x = sum_y = 0
        for index, rgb in enumerate(zip(*bands)):
            if rgb[channel] >= 90 and rgb[channel] - max(rgb[others[0]], rgb[others[1]]) >= 45:
                y, x = divmod(index, image.width)
                count += 1
                sum_x += x
                sum_y += y
        if count < 0.005 * total:
            return None, round(count / total, 4)
        return ((sum_x / count + .5) / image.width, (sum_y / count + .5) / image.height), round(count / total, 4)


def main(*, motion):
    parser = argparse.ArgumentParser(description="Fixed-camera cover marker review")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--marker-color", choices=CHANNELS, required=True)
    parser.add_argument("--region", type=box, required=True, metavar="LEFT,TOP,RIGHT,BOTTOM")
    if motion:
        parser.add_argument("--minimum-shift-pct", type=bounded(1, 100), required=True)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected video.")
    try:
        clip = sample_video(args.input, frame_limit=24, preserve_aspect=False,
                            edge=192, region=args.region, sample_seconds=0.5)
    except (ReviewError, OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(str(error) or "Could not open the selected clip.", file=sys.stderr)
        return 1
    times = []
    timeline = []
    previous = None
    for i, frame in enumerate(clip):
        point, fraction = marker(frame, CHANNELS.index(args.marker_color))
        elapsed = i * 0.5
        if motion and previous is not None and point is not None:
            if 100 * dist(previous, point) >= args.minimum_shift_pct:
                times.append(elapsed)
        previous = point
        timeline.append({"elapsed_s": elapsed, "visible": point is not None, "area_fraction": fraction})
    result = {"analysis_status": "reviewed", "sampled_frames": len(clip), "marker_timeline": timeline}
    if motion:
        result["marker_shift_times_s"] = times
    else:
        result["visible_samples"] = sum(row["visible"] for row in timeline)
        result["missing_samples"] = len(clip) - result["visible_samples"]
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0
