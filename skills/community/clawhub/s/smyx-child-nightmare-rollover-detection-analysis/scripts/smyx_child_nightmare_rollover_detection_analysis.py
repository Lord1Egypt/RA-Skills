"""Nighttime position change log from reviewed observations."""

from skills.video_review_runtime.scripts.measurements import main
from skills.video_review_runtime.scripts.time_records import status_windows, state_totals, longest_streak


def summarize(source):
    states = ("back", "left", "right", "stomach", "obscured")
    rows = status_windows(source, states)
    transitions = [{"time_s": right[0], "from": left[2], "to": right[2]}
                   for left, right in zip(rows, rows[1:])
                   if left[1] == right[0] and left[2] != right[2] and "obscured" not in (left[2], right[2])]
    return {**state_totals(rows, states), "position_changes": transitions}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-child-nightmare-rollover-detection-analysis", lambda: main('Nighttime position change log', summarize)))
