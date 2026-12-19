"""Summaries of timestamped measurements and reviewed intervals."""

from datetime import date, timedelta

from .measurements import bounded, increasing, one_of, records


def iso_date(text):
    parsed = date.fromisoformat(text)
    if text != parsed.isoformat():
        raise ValueError("Use an ISO date in YYYY-MM-DD form.")
    return parsed


def configure_date_range(parser):
    parser.add_argument("--from-date", required=True, type=iso_date)
    parser.add_argument("--to-date", required=True, type=iso_date)


def review_dates(from_date, to_date):
    days = (to_date - from_date).days + 1
    if not 1 <= days <= 31:
        raise ValueError("Choose an ordered date range of up to 31 days.")
    return [from_date + timedelta(days=offset) for offset in range(days)]


def ordered_records(path, fields, *, minimum=2, numeric_only=False):
    rows = records(path, fields, numeric_only=numeric_only)
    if len(rows) < minimum or not increasing([row[0] for row in rows]):
        raise ValueError(f"Provide at least {minimum} records in strictly increasing order.")
    return rows


def ordered_windows(path, fields, *, end_required=None, allow_empty=False):
    rows = records(path, fields, numeric_only=False, allow_empty=allow_empty)
    if any(row[1] <= row[0] for row in rows):
        raise ValueError("Each end time must follow its start time.")
    if any(left[1] > right[0] for left, right in zip(rows, rows[1:])):
        raise ValueError("Use ordered intervals without overlap.")
    if end_required is not None and rows and rows[-1][1] > end_required:
        raise ValueError("An interval extends beyond the review window.")
    return rows


def status_windows(path, statuses):
    seconds = bounded(0, 1e8)
    return ordered_windows(path, {"start_s": seconds, "end_s": seconds,
                                  "state": one_of(*statuses)})


def state_totals(rows, statuses):
    totals = dict.fromkeys(statuses, 0.0)
    for start, end, state in rows:
        totals[state] += end - start
    unlogged = rows[-1][1] - rows[0][0] - sum(totals.values())
    return {"seconds_by_state": {state: round(value, 3) for state, value in totals.items()},
            "unlogged_seconds": round(max(0.0, unlogged), 3)}


def longest_streak(rows, target):
    previous_end = None
    duration = longest = 0.0
    for start, end, state in rows:
        if state != target or previous_end != start:
            duration = 0.0
        if state == target:
            duration += end - start
        longest = max(longest, duration)
        previous_end = end
    return round(longest, 3)


def cycle_summary(windows):
    seconds = sum(end - start for start, end, _ in windows)
    if windows and seconds < 1:
        raise ValueError("Provide at least one second of counted observations.")
    cycles = sum(count for _, _, count in windows)
    return {"observed_seconds": round(seconds, 3), "cycles": cycles,
            "cycles_per_minute": round(60 * cycles / seconds, 3) if seconds else None}
