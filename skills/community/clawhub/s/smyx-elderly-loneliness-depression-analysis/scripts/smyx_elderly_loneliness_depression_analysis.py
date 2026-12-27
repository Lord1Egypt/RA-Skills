"""Review planned companion check-ins against the timestamps actually recorded."""

from collections import Counter
from datetime import datetime
import re

from skills.video_review_runtime.scripts.measurements import csv_rows, main


FIELDS = ("window_start", "window_end", "contact_at")
OFFSET_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?(?:Z|[+-][0-9]{2}:[0-9]{2})")


def timestamp(value):
    if not OFFSET_TIMESTAMP.fullmatch(value):
        raise ValueError("Use an ISO timestamp with hours, minutes and a timezone offset.")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def summarize(path, *, as_of):
    counts = Counter(completed_in_window=0, completed_outside_window=0, unrecorded=0, upcoming=0)
    findings = []
    previous_end = None
    recorded_contacts = set()
    for line, (start_text, end_text, contact_text) in csv_rows(path, FIELDS):
        if len(findings) >= 500:
            raise ValueError("Provide no more than 500 scheduled check-ins.")
        try:
            start, end = timestamp(start_text), timestamp(end_text)
            contact = timestamp(contact_text) if contact_text else None
        except ValueError as error:
            raise ValueError(f"Check the timestamp on row {line}.") from error
        if start >= end or (previous_end is not None and start < previous_end):
            raise ValueError(f"Use ordered, non-overlapping windows on row {line}.")
        if contact is not None:
            if contact in recorded_contacts:
                raise ValueError(f"A recorded contact is assigned more than once on row {line}.")
            recorded_contacts.add(contact)
            if contact > as_of:
                raise ValueError(f"The recorded contact on row {line} is later than the review cutoff.")
            state = "completed_in_window" if start <= contact <= end else "completed_outside_window"
            offset = round((contact - end).total_seconds() / 60, 1) if contact > end else None
        else:
            state = "unrecorded" if end <= as_of else "upcoming"
            offset = None
        counts[state] += 1
        findings.append({"csv_row": line, "state": state, "minutes_after_end": offset})
        previous_end = end
    if not findings:
        raise ValueError("Enter at least one scheduled check-in.")
    return {"schedule_count": len(findings), "counts": dict(counts), "row_findings": findings}


def configure(parser):
    parser.add_argument("--as-of", type=timestamp, required=True,
                        help="Review cutoff as an ISO timestamp with a timezone offset")


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-elderly-loneliness-depression-analysis", lambda: main('Companion check-in schedule review', summarize, configure=configure)))
