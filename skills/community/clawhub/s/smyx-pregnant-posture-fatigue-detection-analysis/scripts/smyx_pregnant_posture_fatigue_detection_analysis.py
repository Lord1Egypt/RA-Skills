"""Posture duration and movement review from reviewed observations."""

from skills.video_review_runtime.scripts.measurements import main
from skills.video_review_runtime.scripts.time_records import status_windows, state_totals, longest_streak


def summarize(source):
    states = ("seated", "standing", "walking", "other")
    rows = status_windows(source, states)
    return {**state_totals(rows, states), "longest_seated_s": longest_streak(rows, "seated"),
            "longest_standing_s": longest_streak(rows, "standing")}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-pregnant-posture-fatigue-detection-analysis", lambda: main('Posture duration and movement review', summarize)))
