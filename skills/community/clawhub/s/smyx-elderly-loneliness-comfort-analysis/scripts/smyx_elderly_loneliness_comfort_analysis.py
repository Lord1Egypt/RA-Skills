"""Summarize verified caregiver visits by day."""
from collections import defaultdict

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of, records
from skills.video_review_runtime.scripts.time_records import iso_date


def summarize(path):
    fields = {"date": iso_date, "duration_min": bounded(0.1, 1440),
              "type": one_of("in_person", "remote")}
    daily = defaultdict(lambda: {"in_person_min": 0.0, "remote_min": 0.0, "visits": 0})
    for day, duration, kind in records(path, fields, numeric_only=False):
        values = daily[day]
        values[kind + "_min"] += duration
        values["visits"] += 1
        if values["in_person_min"] + values["remote_min"] > 1440:
            raise ValueError("Check for overlapping or repeated visits on one date.")
    return {"days": [{"date": day.isoformat(), **daily[day]} for day in sorted(daily)],
            "recorded_visits": sum(values["visits"] for values in daily.values())}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-elderly-loneliness-comfort-analysis", lambda: main('Reviewed companion visits', summarize)))
