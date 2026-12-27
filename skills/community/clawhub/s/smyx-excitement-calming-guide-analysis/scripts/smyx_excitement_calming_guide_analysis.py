"""Activity settling interval review from reviewed observations."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_records, ordered_windows


def summarize(source):
    samples = ordered_records(source, {"time_s": bounded(0, 86400), "state": one_of("active", "calm")})
    started = None
    delays = []
    for second, state in samples:
        if state == "active" and started is None:
            started = second
        if state == "calm" and started is not None:
            delays.append(round(second - started, 3))
            started = None
    return {"completed_transitions": len(delays), "settling_seconds": delays,
            "open_active_start_s": started}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-excitement-calming-guide-analysis", lambda: main('Activity settling interval review', summarize)))
