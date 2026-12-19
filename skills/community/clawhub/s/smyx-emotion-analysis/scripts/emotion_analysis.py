"""Summarize dates and labels recorded by the owner of a personal mood diary."""

from collections import Counter, defaultdict

from skills.video_review_runtime.scripts.measurements import main, one_of, records
from skills.video_review_runtime.scripts.time_records import configure_date_range, iso_date, review_dates


LABELS = ("calm", "pleasant", "neutral", "tense", "low", "other")
FIELDS = {"date": iso_date, "label": one_of(*LABELS)}


def summarize(path, *, from_date, to_date):
    days = review_dates(from_date, to_date)
    daily = defaultdict(Counter)
    for day, label in records(path, FIELDS, numeric_only=False, allow_empty=True):
        if from_date <= day <= to_date:
            daily[day][label] += 1
    return {
        "days_recorded": len(daily),
        "days_without_entries": [day.isoformat() for day in days if day not in daily],
        "total_entries": sum(sum(labels.values()) for labels in daily.values()),
        "daily_labels": [{"date": day.isoformat(), "counts": dict(daily[day])} for day in sorted(daily)],
    }


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("emotion-analysis", lambda: main('Personal self-reported mood diary review', summarize, configure=configure_date_range)))
