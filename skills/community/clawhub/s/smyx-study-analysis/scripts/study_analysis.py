"""Summarize reviewed reading, writing and break intervals."""
from skills.video_review_runtime.scripts.measurements import main
from skills.video_review_runtime.scripts.time_records import longest_streak, state_totals, status_windows

STATES = ("reading", "writing", "break", "unobserved")


def summarize(path):
    rows = status_windows(path, STATES)
    study = [(start, end, "study" if state in ("reading", "writing") else state)
             for start, end, state in rows]
    return {**state_totals(rows, STATES), "longest_reviewed_study_seconds": longest_streak(study, "study")}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("study-analysis", lambda: main('Reviewed study activity log', summarize)))
