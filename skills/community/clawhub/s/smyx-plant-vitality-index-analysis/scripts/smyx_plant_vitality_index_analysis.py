"""Compare repeated, calibrated leaf measurements from the same plant."""
from datetime import date

from skills.video_review_runtime.scripts.measurements import bounded, increasing, main, records


def summarize(path):
    fields = {"date": date.fromisoformat, "area_mm2": bounded(0, 1e10),
              "visible_leaves": bounded(0, 100_000, int), "greenness_0_255": bounded(0, 255)}
    rows = records(path, fields, numeric_only=False)
    if len(rows) < 2 or not increasing([day for day, *_ in rows]):
        raise ValueError("Provide at least two dates in increasing order, one row per date.")
    (first_day, first_area, first_leaves, first_green) = rows[0]
    (last_day, last_area, last_leaves, last_green) = rows[-1]
    elapsed = (last_day - first_day).days
    area_change = last_area - first_area
    result = {"observations": len(rows), "first_date": first_day.isoformat(), "last_date": last_day.isoformat(),
              "elapsed_days": elapsed, "first_area_mm2": first_area, "last_area_mm2": last_area,
              "area_change_mm2": round(area_change, 3), "net_area_change_mm2_per_day": round(area_change / elapsed, 3),
              "visible_leaf_count_change": last_leaves - first_leaves,
              "greenness_point_change": round(last_green - first_green, 3)}
    return result


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-plant-vitality-index-analysis", lambda: main('Repeated plant leaf measurements', summarize)))
