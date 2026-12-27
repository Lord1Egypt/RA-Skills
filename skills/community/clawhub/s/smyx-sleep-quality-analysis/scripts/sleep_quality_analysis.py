"""Summarize logged rest coverage and recorded awakenings."""
from statistics import median

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import iso_date, ordered_records


def summarize(path):
    minutes = bounded(0, 24 * 60)
    fields = {"date": iso_date, "in_bed_min": minutes, "awake_in_bed_min": minutes,
              "awake_periods": bounded(0, 1440, int)}
    rows = ordered_records(path, fields, minimum=1)
    nights = []
    for day, in_bed, awake, events in rows:
        if in_bed <= 0 or awake > in_bed:
            raise ValueError("Awake-in-bed minutes must fit within a positive in-bed duration.")
        nights.append({"date": day.isoformat(), "logged_rest_min": round(in_bed - awake, 3),
                       "logged_awake_in_bed_min": awake, "logged_awake_periods": events})
    return {"nights": nights, "median_logged_rest_min": median(n["logged_rest_min"] for n in nights)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("sleep-quality-analysis", lambda: main('User-maintained rest diary', summarize)))
