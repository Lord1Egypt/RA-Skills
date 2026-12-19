"""Summarize manually counted repetitions for reviewed windows."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import cycle_summary, ordered_windows

CONTEXTS = ("structured_activity", "free_activity", "transition")


def summarize(path):
    seconds = bounded(0, 1e8)
    fields = {"start_s": seconds, "end_s": seconds, "context": one_of(*CONTEXTS),
              "repetitions": bounded(0, 100000, int)}
    rows = ordered_windows(path, fields)
    if any(end - start < 1 for start, end, _, _ in rows):
        raise ValueError("Each reviewed window must be at least one second.")
    overall = cycle_summary([(start, end, count) for start, end, _, count in rows])
    gaps = sum(right[0] - left[1] for left, right in zip(rows, rows[1:]))
    by_context = {}
    for context in CONTEXTS:
        windows = [(start, end, count) for start, end, label, count in rows if label == context]
        if windows:
            by_context[context] = cycle_summary(windows)
    return {"reviewed": overall, "by_context": by_context, "unreviewed_between_windows_seconds": round(gaps, 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("autism-analysis", lambda: main('Repeated movement observation log', summarize)))
