"""Compare repeat measurements with the same pet's supplied baseline."""
from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import cycle_summary, ordered_windows


def summarize(path):
    seconds = bounded(0, 1e8)
    windows = ordered_windows(path, {"start_s": seconds, "end_s": seconds,
                                     "breathing_cycles": bounded(0, 1e5, int),
                                     "period": one_of("baseline", "current")})
    baseline = cycle_summary([(a, b, n) for a, b, n, period in windows if period == "baseline"])
    current = cycle_summary([(a, b, n) for a, b, n, period in windows if period == "current"])
    if not baseline["observed_seconds"] or not current["observed_seconds"]:
        raise ValueError("Provide both baseline and current resting observations.")
    delta = current["cycles_per_minute"] - baseline["cycles_per_minute"]
    return {"baseline": baseline, "current": current, "change_cycles_per_minute": round(delta, 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-respiratory-rate-abnormal-detect-analysis", lambda: main('Pet resting breathing count comparison', summarize)))
