"""Find pause-and-resume sequences in manual visible activity marks."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_windows


def configure(parser):
    parser.add_argument("--min-pause-s", type=bounded(0.1, 120), default=0.5)


def summarize(path, min_pause_s):
    seconds = bounded(0, 1e8)
    fields = {"start_s": seconds, "end_s": seconds, "state": one_of("activity", "pause", "unusable")}
    rows = ordered_windows(path, fields, allow_empty=True)
    merged = []
    for start, end, state in rows:
        if merged and merged[-1][1:] == (start, state):
            merged[-1] = (merged[-1][0], end, state)
        else:
            merged.append((start, end, state))
    pauses = []
    for before, pause, after in zip(merged, merged[1:], merged[2:]):
        if (before[2] == after[2] == "activity" and pause[2] == "pause"
                and before[1] == pause[0] and pause[1] == after[0]):
            duration = round(pause[1] - pause[0], 6)
            if duration >= min_pause_s:
                pauses.append({"start_s": pause[0], "resume_s": pause[1], "duration_s": duration})
    return {"confirmed_pause_count": len(pauses), "confirmed_pauses": pauses}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-anxiety-behavior-recognition-analysis", lambda: main('Activity pause and resume review', summarize, configure=configure)))
