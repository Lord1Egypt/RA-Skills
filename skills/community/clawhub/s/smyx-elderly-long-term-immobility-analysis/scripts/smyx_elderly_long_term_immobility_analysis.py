"""Review manually annotated activity and a continuous still interval."""
from skills.video_review_runtime.scripts.measurements import main
from skills.video_review_runtime.scripts.time_records import longest_streak, state_totals, status_windows

STATES = ("moving", "still", "unobserved")


def summarize(path):
    rows = status_windows(path, STATES)
    return {**state_totals(rows, STATES), "longest_verified_still_seconds": longest_streak(rows, "still")}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-elderly-long-term-immobility-analysis", lambda: main('Reviewed still intervals', summarize)))
