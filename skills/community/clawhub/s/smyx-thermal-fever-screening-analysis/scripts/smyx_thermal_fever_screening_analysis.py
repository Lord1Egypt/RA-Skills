"""Compare paired thermal and reference instrument measurements."""
from decimal import Decimal
from statistics import mean

from skills.video_review_runtime.scripts.measurements import bounded, main, records


def configure(parser):
    parser.add_argument("--tolerance-c", type=bounded(0.01, 20, Decimal), required=True)


def summarize(source, *, tolerance_c):
    accepted_temperature = bounded(0, 100, Decimal)
    rows = records(source, {"thermal_c": accepted_temperature, "reference_c": accepted_temperature})
    differences = [thermal - reference for thermal, reference in rows]
    errors = [abs(difference) for difference in differences]
    return {"paired_readings": len(rows), "tolerance_c": float(tolerance_c),
            "mean_signed_difference_c": float(round(mean(differences), 3)),
            "mean_absolute_difference_c": float(round(mean(errors), 3)),
            "largest_absolute_difference_c": float(round(max(errors), 3)),
            "pairs_outside_tolerance": sum(error > tolerance_c for error in errors)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-thermal-fever-screening-analysis", lambda: main('Thermal instrument comparison', summarize, configure=configure)))
