"""Review periods recorded as travel, breaks or transfers."""

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import longest_streak, state_totals, status_windows


ACTIVITIES = ("travel", "break", "transfer")


def configure(parser):
    parser.add_argument("--review-after-min", type=bounded(5, 720), required=True)


def summarize(source, *, review_after_min):
    rows = status_windows(source, ACTIVITIES)
    intervals = []
    for start, end, state in rows:
        if state != "travel":
            continue
        if intervals and intervals[-1][1] == start:
            intervals[-1][1] = end
        else:
            intervals.append([start, end])
    return {
        **state_totals(rows, ACTIVITIES),
        "longest_travel_s": longest_streak(rows, "travel"),
        "longest_recorded_break_s": longest_streak(rows, "break"),
        "long_travel_segments": [{"start_s": start, "end_s": end, "duration_s": round(end - start, 3)}
                                 for start, end in intervals if end - start >= review_after_min * 60],
    }


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-commuter-fatigue-care-analysis", lambda: main('Commute timing and break review', summarize, configure=configure)))
