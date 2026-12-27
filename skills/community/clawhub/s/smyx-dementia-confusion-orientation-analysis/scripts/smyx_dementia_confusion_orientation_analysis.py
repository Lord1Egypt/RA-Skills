"""Compare selected time and place notes with the reviewer's reference entries."""

from collections import Counter
from datetime import date, time
import re
import unicodedata

from skills.video_review_runtime.scripts.measurements import csv_rows, main


FIELDS = ("field", "expected", "recorded")
SUPPORTED = {"date", "time", "place"}
MAX_ROWS = 250
MAX_VALUE = 160


def normalize(value, field):
    value = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
    if not value or len(value) > MAX_VALUE or any(unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("Enter one short, readable value.")
    if field == "date":
        match = re.fullmatch(r"(\d{4})年(\d{1,2})月(\d{1,2})日", value)
        if match:
            value = f"{int(match[1]):04d}-{int(match[2]):02d}-{int(match[3]):02d}"
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Use YYYY-MM-DD or a full Chinese calendar date.")
        return date.fromisoformat(value).isoformat()
    if field == "time":
        if not re.fullmatch(r"[0-9]{1,2}:[0-9]{2}", value):
            raise ValueError("Use 24-hour local time with minutes.")
        hour, minute = map(int, value.split(":"))
        return time(hour, minute).isoformat(timespec="minutes")
    return value


def compare(path):
    totals = Counter(matched=0, differs=0, unrecorded=0, invalid_format=0)
    findings = []
    for line, (field, expected, recorded) in csv_rows(path, FIELDS):
        if len(findings) >= MAX_ROWS or field not in SUPPORTED:
            raise ValueError("Provide up to 250 date, time or place rows.")
        labels = expected.split("|")
        if len(labels) > 8 or (field != "place" and len(labels) != 1):
            raise ValueError(f"Check the reference entries on row {line}.")
        try:
            reference = {normalize(item, field) for item in labels}
        except ValueError as error:
            raise ValueError(f"Invalid reference value on row {line}.") from error
        if not recorded:
            state = "unrecorded"
        else:
            try:
                actual = normalize(recorded, field)
                state = "matched" if actual in reference else "differs"
            except ValueError:
                state = "invalid_format"
        totals[state] += 1
        findings.append({"csv_row": line, "field": field, "state": state})
    if not findings:
        raise ValueError("Enter at least one reference and observation row.")
    return {"checked_rows": len(findings), "counts": dict(totals), "row_findings": findings}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-dementia-confusion-orientation-analysis", lambda: main('Date, time and place note review', compare)))
