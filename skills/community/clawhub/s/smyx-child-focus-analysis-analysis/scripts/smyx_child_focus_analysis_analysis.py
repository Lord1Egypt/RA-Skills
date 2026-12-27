"""Learning Step Sequence Review for explicitly selected data."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_records


STEPS = ("read_done", "activity_done", "review_done")


def summarize(source):
    rows = ordered_records(source, {"time_s": bounded(0, 86400),
                                     "event": one_of("start", *STEPS, "pause", "resume")})
    if rows[0][1] != "start" or any(event == "start" for _, event in rows[1:]):
        raise ValueError("Supply one task log beginning with start.")
    found = {}
    unexpected = []
    for timestamp, event in rows[1:]:
        if event in ("pause", "resume"):
            continue
        if len(found) < len(STEPS) and event == STEPS[len(found)]:
            found[event] = round(timestamp - rows[0][0], 3)
        else:
            unexpected.append({"time_s": timestamp, "event": event})
    return {"completed_steps_s": found, "missing_steps": list(STEPS[len(found):]),
            "out_of_order_or_duplicate": unexpected}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-child-focus-analysis-analysis", lambda: main('Learning step sequence review', summarize)))
