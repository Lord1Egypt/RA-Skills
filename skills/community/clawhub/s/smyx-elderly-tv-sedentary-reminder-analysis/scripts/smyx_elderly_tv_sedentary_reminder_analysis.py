"""Summarize verified seated viewing and longest continuous segment."""
from skills.video_review_runtime.scripts.measurements import main
from skills.video_review_runtime.scripts.time_records import longest_streak, state_totals, status_windows

STATES = ("seated_viewing", "viewing_upright", "not_viewing", "unobserved")


def summarize(path):
    rows = status_windows(path, STATES)
    summary = state_totals(rows, STATES)
    totals = summary["seconds_by_state"]
    summary["total_verified_viewing_seconds"] = round(totals["seated_viewing"] + totals["viewing_upright"], 3)
    summary["longest_seated_viewing_seconds"] = longest_streak(rows, "seated_viewing")
    return summary


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-elderly-tv-sedentary-reminder-analysis", lambda: main('Reviewed television viewing and seated intervals', summarize)))
