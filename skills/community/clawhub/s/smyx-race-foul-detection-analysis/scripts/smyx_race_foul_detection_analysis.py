"""Compare video-marked lane crossings with a supplied official start timestamp."""
from skills.video_review_runtime.scripts.measurements import bounded, main, records


def configure(parser):
    parser.add_argument("--official-start-s", required=True, type=bounded(0, 1e8))
    parser.add_argument("--tolerance-s", required=True, type=bounded(0, 60))


def summarize(path, official_start_s, tolerance_s):
    rows = records(path, {"lane": bounded(1, 100, int), "first_crossing_s": bounded(0, 1e8)})
    if len({lane for lane, _ in rows}) != len(rows):
        raise ValueError("Provide at most one first crossing time per lane.")
    events = []
    for lane, crossing in sorted(rows):
        offset = round(crossing - official_start_s, 6)
        events.append({"lane": lane, "offset_s": offset,
                       "early_candidate": offset < -tolerance_s})
    return {"official_start_s": official_start_s, "tolerance_s": tolerance_s, "lanes": events}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-race-foul-detection-analysis", lambda: main('Race start timing review', summarize, configure=configure)))
