"""Summarize manually verified step events on a continuous time base."""
from statistics import median

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--distance-between-first-last-m", type=bounded(0.001, 10000))


def summarize(path, distance_between_first_last_m):
    events = [time for (time,) in ordered_records(path, {"elapsed_s": bounded(0, 1e8)}, minimum=3)]
    deltas = [right - left for left, right in zip(events, events[1:])]
    duration = events[-1] - events[0]
    if duration < 1:
        raise ValueError("Provide at least one second between the first and last step.")
    output = {"observed_steps": len(events), "elapsed_first_to_last_s": round(duration, 3),
              "cadence_steps_per_min": round(60 * len(deltas) / duration, 3),
              "median_step_interval_s": round(median(deltas), 3)}
    if distance_between_first_last_m is not None:
        output["average_speed_m_s"] = round(distance_between_first_last_m / duration, 3)
    return output


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-elderly-gait-instability-detection-analysis", lambda: main('Recorded step cadence', summarize, configure=configure)))
