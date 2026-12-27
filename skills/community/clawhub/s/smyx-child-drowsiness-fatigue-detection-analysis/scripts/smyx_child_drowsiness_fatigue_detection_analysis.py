"""Summarize timestamped, manually reviewed eyelid observations."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--max-gap-s", type=bounded(0.001, 10), default=0.3)


def summarize(source, *, max_gap_s):
    rows = ordered_records(source, {"time_s": bounded(0, 86400),
                                   "state": one_of("open", "closed", "obscured")}, numeric_only=False)
    windows = []
    observed = 0.0
    for (start, left), (end, right) in zip(rows, rows[1:]):
        elapsed = end - start
        if elapsed - max_gap_s > 1e-9 or "obscured" in (left, right):
            continue
        observed += elapsed
        if left == right == "closed":
            if windows and windows[-1][1] == start:
                windows[-1][1] = end
            else:
                windows.append([start, end])
    intervals = [{"start_s": start, "end_s": end, "duration_s": round(end - start, 3)}
                 for start, end in windows]
    return {"supported_closed_intervals": intervals,
            "longest_supported_closed_s": max((item["duration_s"] for item in intervals), default=0.0),
            "visible_adjacent_s": round(observed, 3),
            "unobserved_s": round(max(0.0, rows[-1][0] - rows[0][0] - observed), 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-child-drowsiness-fatigue-detection-analysis", lambda: main('Eyelid observation log', summarize, configure=configure)))
