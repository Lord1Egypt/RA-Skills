"""Departure and return interval comparison from reviewed observations."""

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_records, ordered_windows


def summarize(source):
    before, after = periods = ("before_departure", "after_return")
    seconds = bounded(0, 86400)
    rows = ordered_windows(source, {"start_s": seconds, "end_s": seconds,
                                   "period": one_of(*periods), "state": one_of("active", "quiet")})
    totals = dict.fromkeys(periods, 0.0)
    active = dict.fromkeys(periods, 0.0)
    for start, end, period, state in rows:
        totals[period] += end - start
        if state == "active":
            active[period] += end - start
    if not all(totals.values()):
        raise ValueError("Include observations both before departure and after return.")
    if any(left[2] == after and right[2] == before for left, right in zip(rows, rows[1:])):
        raise ValueError("Before-departure records must come first.")
    share = {period: round(100 * active[period] / totals[period], 3) for period in periods}
    return {"observed_seconds": totals, "active_pct": share,
            "active_share_change_pp": round(share[after] - share[before], 3)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-separation-anxiety-relief-analysis", lambda: main('Departure and return interval comparison', summarize)))
