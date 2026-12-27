"""Calculate gill-cover cadence from timed, manually counted windows."""
from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import cycle_summary, ordered_windows


def summarize(path):
    seconds = bounded(0, 1e8)
    windows = ordered_windows(path, {"start_s": seconds, "end_s": seconds,
                                     "gill_cycles": bounded(0, 1e5, int)})
    return {"overall": cycle_summary(windows),
            "windows": [{"start_s": a, "end_s": b, **cycle_summary([(a, b, count)])}
                        for a, b, count in windows[:30]]}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-fish-respiratory-rate-monitor-analysis", lambda: main('Recorded fish gill-cover cadence', summarize)))
