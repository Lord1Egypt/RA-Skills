"""List upcoming and overdue appointments from a user-maintained plan."""
from datetime import date, timedelta

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of, records
from skills.video_review_runtime.scripts.time_records import iso_date


def appointment(text):
    if not 0 < len(text) <= 100 or not text.isprintable():
        raise ValueError("Use a short printable appointment label.")
    return text


def configure(parser):
    parser.add_argument("--as-of", required=True, type=iso_date)
    parser.add_argument("--days-ahead", type=bounded(0, 366, int), default=30)


def summarize(path, as_of, days_ahead):
    fields = {"appointment": appointment, "due_on": iso_date,
              "status": one_of("scheduled", "completed", "cancelled")}
    end = as_of + timedelta(days=min(days_ahead, date.max.toordinal() - as_of.toordinal()))
    rows = records(path, fields, numeric_only=False)
    items = [{"appointment": name, "due_on": due.isoformat(), "days_until": (due - as_of).days}
             for name, due, status in rows if status == "scheduled" and due <= end]
    items.sort(key=lambda row: (row["due_on"], row["appointment"]))
    return {"as_of": as_of.isoformat(), "through": end.isoformat(),
            "overdue": [item for item in items if item["days_until"] < 0],
            "upcoming": [item for item in items if item["days_until"] >= 0]}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-vaccination-reminder-analysis", lambda: main('Recorded care appointment reminder', summarize, configure=configure)))
