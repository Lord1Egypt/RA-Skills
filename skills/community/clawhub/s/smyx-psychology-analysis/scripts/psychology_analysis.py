"""Summarize reviewed activity, pauses and interaction in a clip."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_windows

STATES = ("activity", "pause", "interaction", "unusable")
SECONDS = bounded(0, 1e8)


def configure(parser):
    parser.add_argument("--clip-seconds", type=bounded(0.001, 1e8), required=True)


def summarize(path, clip_seconds):
    fields = {"start_s": SECONDS, "end_s": SECONDS, "state": one_of(*STATES)}
    rows = ordered_windows(path, fields, end_required=clip_seconds, allow_empty=True)
    seconds = dict.fromkeys(STATES, 0.0)
    timeline = []
    for start, end, state in rows:
        seconds[state] += end - start
        timeline.append({"start_s": start, "end_s": end, "state": state})
    return {"clip_seconds": clip_seconds, "timeline": timeline,
            "unreviewed_seconds": round(max(0.0, clip_seconds - sum(seconds.values())), 3),
            "seconds_by_state": {state: round(value, 3) for state, value in seconds.items()}}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("psychology-analysis", lambda: main('Activity and interaction clip log', summarize, configure=configure)))
