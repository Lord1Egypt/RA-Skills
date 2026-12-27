"""Calculate use time and recorded strokes in reviewed scratching intervals."""
from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_windows


def configure(parser):
    parser.add_argument("--join-gap-s", type=bounded(0, 120), default=0)


def summarize(path, join_gap_s):
    seconds = bounded(0, 1e8)
    rows = ordered_windows(path, {"start_s": seconds, "end_s": seconds,
                                 "recorded_strokes": bounded(1, 1e5, int)})
    sessions = 1 + sum(right[0] - left[1] > join_gap_s for left, right in zip(rows, rows[1:]))
    active = sum(end - start for start, end, _ in rows)
    if active < 1:
        raise ValueError("Provide at least one second of reviewed scratching.")
    strokes = sum(number for _, _, number in rows)
    return {"sessions": sessions, "observed_active_seconds": round(active, 3),
            "recorded_strokes": strokes, "strokes_per_active_second": round(strokes / active, 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-pet-scratch-frequency-intensity-analysis", lambda: main('Reviewed scratching-board intervals', summarize, configure=configure)))
