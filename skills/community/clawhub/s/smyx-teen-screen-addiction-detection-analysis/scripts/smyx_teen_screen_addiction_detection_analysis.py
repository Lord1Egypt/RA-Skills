"""Summarize timestamped device usage grouped by exported category."""
from collections import defaultdict

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_windows


def category(text):
    if not 0 < len(text) <= 50 or not text.isprintable():
        raise ValueError("Use a short printable category label.")
    return text


def summarize(path):
    seconds = bounded(0, 1e8)
    windows = ordered_windows(path, {"start_s": seconds, "end_s": seconds, "category": category})
    totals = defaultdict(float)
    for start, end, label in windows:
        totals[label] += end - start
    return {"covered_seconds": round(sum(totals.values()), 3),
            "seconds_by_category": {label: round(totals[label], 3) for label in sorted(totals)},
            "longest_single_record_seconds": round(max(b - a for a, b, _ in windows), 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-teen-screen-addiction-detection-analysis", lambda: main('Exported screen-use timing review', summarize)))
