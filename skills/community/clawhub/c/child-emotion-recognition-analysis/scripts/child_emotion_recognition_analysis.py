"""Pair selected, manually marked offers and receipts in a play clip."""

from skills.video_review_runtime.scripts.measurements import bounded, increasing, main, one_of, records


def configure(parser):
    parser.add_argument("--clip-seconds", type=bounded(0.001, 86400), required=True)
    parser.add_argument("--max-gap-s", type=bounded(0.1, 60), default=4)


def summarize(path, clip_seconds, max_gap_s):
    fields = {"time_s": bounded(0, clip_seconds), "event": one_of("offer", "receive", "view_lost")}
    rows = records(path, fields, allow_empty=True, numeric_only=False)
    if not increasing([when for when, _ in rows]):
        raise ValueError("Use strictly increasing times in the selected clip.")

    exchanges = []
    unmatched = []
    pending = None
    for when, event in rows:
        if event == "receive" and pending is not None and when - pending <= max_gap_s:
            exchanges.append({"offer_s": pending, "receive_s": when, "elapsed_s": round(when - pending, 3)})
            pending = None
            continue
        if pending is not None:
            unmatched.append({"time_s": pending, "event": "offer"})
            pending = None
        if event == "offer":
            pending = when
        elif event == "receive":
            unmatched.append({"time_s": when, "event": "receive"})

    if pending is not None:
        unmatched.append({"time_s": pending, "event": "offer"})
    return {"clip_seconds": clip_seconds, "exchanges": exchanges, "unmatched": unmatched,
            "view_interruption_count": sum(event == "view_lost" for _, event in rows)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("child-emotion-recognition-analysis", lambda: main('Play turn timing review', summarize, configure=configure)))
