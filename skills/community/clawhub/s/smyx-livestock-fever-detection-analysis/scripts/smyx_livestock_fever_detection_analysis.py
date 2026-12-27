"""Summarize animal temperature readings from a supplied thermometer log."""
from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--review-above-c", type=bounded(0, 80))


def summarize(path, review_above_c):
    rows = ordered_records(path, {"elapsed_min": bounded(0, 1e8), "measured_temperature_c": bounded(0, 80)},
                           minimum=1)
    temperatures = [value for _, value in rows]
    marked = None
    if review_above_c is not None:
        marked = [time for time, value in rows if value > review_above_c]
    return {"measurements": len(rows), "minimum_c": min(temperatures), "maximum_c": max(temperatures),
            "latest_c": temperatures[-1], "change_c": round(temperatures[-1] - temperatures[0], 6),
            "above_operator_limit_count": len(marked) if marked is not None else None,
            "above_operator_limit_elapsed_min": marked[:20] if marked is not None else None}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-livestock-fever-detection-analysis", lambda: main('Livestock thermometer readings', summarize, configure=configure)))
