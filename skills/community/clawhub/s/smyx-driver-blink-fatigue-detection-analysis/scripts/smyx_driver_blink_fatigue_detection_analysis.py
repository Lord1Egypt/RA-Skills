"""Compute timing from reviewed complete eye-closure events."""
from statistics import mean

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_windows


def configure(parser):
    parser.add_argument("--fully-observed-s", required=True, type=bounded(1, 1e8))


def summarize(path, fully_observed_s):
    seconds = bounded(0, 1e8)
    windows = ordered_windows(path, {"start_s": seconds, "end_s": seconds}, end_required=fully_observed_s, allow_empty=True)
    durations = [end - start for start, end in windows]
    return {"observed_seconds": fully_observed_s, "complete_closures": len(durations),
            "closures_per_minute": round(60 * len(durations) / fully_observed_s, 3),
            "mean_closure_seconds": round(mean(durations), 3) if durations else None,
            "maximum_closure_seconds": round(max(durations), 3) if durations else None,
            "closure_pct_of_observed": round(100 * sum(durations) / fully_observed_s, 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-driver-blink-fatigue-detection-analysis", lambda: main('Reviewed eye-closure timing', summarize, configure=configure)))
