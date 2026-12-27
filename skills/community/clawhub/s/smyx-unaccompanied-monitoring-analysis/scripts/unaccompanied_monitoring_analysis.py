"""Separate annotated alone time, companionship and unavailable intervals."""
from skills.video_review_runtime.scripts.measurements import main
from skills.video_review_runtime.scripts.time_records import longest_streak, state_totals, status_windows

STATES = ("alone", "with_companion", "outside_view", "unobserved")


def summarize(path):
    rows = status_windows(path, STATES)
    return {**state_totals(rows, STATES), "longest_verified_alone_seconds": longest_streak(rows, "alone")}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("unaccompanied-monitoring-analysis", lambda: main('Reviewed companion-presence intervals', summarize)))
