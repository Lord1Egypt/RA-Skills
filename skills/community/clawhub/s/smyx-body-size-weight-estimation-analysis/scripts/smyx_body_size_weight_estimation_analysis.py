"""Convert explicitly calibrated outline lengths and keep scale readings separate."""
from skills.video_review_runtime.scripts.measurements import bounded, main, one_of, records


def optional_weight(text):
    return bounded(0.01, 1500)(text) if text else None


def summarize(path):
    positive = bounded(0.01, 1e6)
    rows = records(path, {"view": one_of("front", "side", "top", "rear"), "length_px": positive,
                          "reference_px": positive, "reference_cm": bounded(0.01, 1000),
                          "scale_kg": optional_weight}, numeric_only=False)
    outlines = {}
    weights = {}
    for view, length, reference, cm, weight in rows:
        if view in outlines:
            raise ValueError("Measure each view once.")
        outlines[view] = round(cm * length / reference, 3)
        if weight is not None:
            weights[view] = weight
    return {"profile_length_cm": outlines, "scale_readings_kg": weights}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-body-size-weight-estimation-analysis", lambda: main('Calibrated outline measurements', summarize)))
