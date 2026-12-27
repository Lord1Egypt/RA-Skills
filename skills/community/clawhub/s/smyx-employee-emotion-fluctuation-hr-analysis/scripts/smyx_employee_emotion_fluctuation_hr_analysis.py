"""Summarize paired, voluntary ratings at team level without emitting row data."""

import re
from statistics import median

from skills.video_review_runtime.scripts.measurements import bounded, csv_rows, main


FIELDS = ("response_code", "before", "after")
CODE = re.compile(r"[0-9a-f]{32}")
rating = bounded(1, 5, parse=int)
MINIMUM_COMPLETE = 8


def summarize(path):
    codes = set()
    changes = []
    for line, (code, before, after) in csv_rows(path, FIELDS):
        if len(codes) >= 500 or CODE.fullmatch(code) is None:
            raise ValueError(f"Use a 32-character random response code on row {line}. Maximum 500 rows.")
        if code in codes:
            raise ValueError(f"Duplicate response code on row {line}.")
        codes.add(code)
        try:
            start = rating(before) if before else None
            end = rating(after) if after else None
        except ValueError as error:
            raise ValueError(f"Use 1–5 integer ratings on row {line}.") from error
        if start is not None and end is not None:
            changes.append(end - start)
    if len(changes) < MINIMUM_COMPLETE:
        return {"report_state": "insufficient_complete_responses", "median_change": None}
    return {"report_state": "reviewed", "median_change": median(changes)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-employee-emotion-fluctuation-hr-analysis", lambda: main('Anonymous paired team self-report summary', summarize)))
