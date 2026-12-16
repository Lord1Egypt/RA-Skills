"""Measure how long a visibly tracked single person occupies a marked video region."""

from skills.video_review_runtime.scripts.media_pose import (
    SAMPLE_INTERVAL, run_clip, visible_midpoint, point_in_region,
)


def summarize(frames, *, region, min_seconds):
    intervals = []
    start = None
    last_inside = None
    visible_samples = 0
    for index, frame in enumerate(frames):
        hips = visible_midpoint(frame, (23, 24))
        if hips is not None:
            visible_samples += 1
        inside = hips is not None and point_in_region(hips, region)
        if inside:
            if start is None:
                start = index
            last_inside = index
        elif start is not None:
            intervals.append((start, last_inside))
            start = None
    if start is not None:
        intervals.append((start, last_inside))
    if visible_samples < 4:
        return {"measurement_state": "visibility_insufficient", "visible_samples": visible_samples,
                "candidate_count": 0, "region_dwell": []}
    events = []
    for a, b in intervals:
        duration = (b - a) * SAMPLE_INTERVAL
        if duration >= min_seconds:
            events.append({"first_inside_s": a * SAMPLE_INTERVAL, "last_inside_s": b * SAMPLE_INTERVAL,
                           "observed_duration_s": duration})
    return {"measurement_state": "reviewed", "visible_samples": visible_samples,
            "candidate_count": len(events), "region_dwell": events}


if __name__ == "__main__":
    raise SystemExit(run_clip("Single-person marked-zone dwell review", summarize, dwell=True))
