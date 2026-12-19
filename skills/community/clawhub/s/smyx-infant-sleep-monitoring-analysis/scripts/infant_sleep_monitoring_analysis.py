"""Summarize caregiver-recorded sleep intervals within a review window."""
from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import longest_streak, ordered_windows

STATES = ("asleep", "awake", "unobserved")


def configure(parser):
    parser.add_argument("--window-seconds", type=bounded(1, 86400), required=True)


def summarize(path, window_seconds):
    seconds = bounded(0, window_seconds)
    rows = ordered_windows(path, {"start_s": seconds, "end_s": seconds, "state": one_of(*STATES)})
    asleep = sum(end - start for start, end, state in rows if state == "asleep")
    awake = sum(end - start for start, end, state in rows if state == "awake")
    return {"asleep_seconds": round(asleep, 3), "awake_seconds": round(awake, 3),
            "unknown_seconds": round(max(0, window_seconds - asleep - awake), 3),
            "longest_asleep_seconds": longest_streak(rows, "asleep")}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("infant-sleep-monitoring-analysis", lambda: main('Reviewed infant sleep diary', summarize, configure=configure)))
