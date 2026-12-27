"""Integrate measured irradiance within observed segments."""
from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--max-gap-s", required=True, type=bounded(0.001, 3600))


def summarize(path, max_gap_s):
    rows = ordered_records(path, {"elapsed_s": bounded(0, 1e8),
                                  "irradiance_uw_cm2": bounded(0, 1e8)})
    covered = dose = 0.0
    for (start, left), (end, right) in zip(rows, rows[1:]):
        duration = end - start
        if duration <= max_gap_s:
            covered += duration
            dose += (left + right) * duration / 2
    duration = rows[-1][0] - rows[0][0]
    return {"measured_span_seconds": round(duration, 6), "covered_seconds": round(covered, 6),
            "unmeasured_gap_seconds": round(max(0.0, duration - covered), 6),
            "integrated_uj_cm2": round(dose, 6) if covered else None,
            "peak_irradiance_uw_cm2": max(value for _, value in rows)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-uv-safety-monitor-analysis", lambda: main('Measured UV irradiance integral', summarize, configure=configure)))
