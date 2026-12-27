"""Compare corresponding calibrated outlines in pet silhouette views."""
from skills.video_review_runtime.scripts.measurements import bounded, main, one_of, records


def summarize(path):
    fields = {"view": one_of("top", "side"), "axis": one_of("torso_length", "torso_cross"),
              "pixels": bounded(1, 1e6), "scale_cm_per_pixel": bounded(0.0001, 100)}
    measured = {"top": {}, "side": {}}
    for view, axis, pixels, scale in records(path, fields, numeric_only=False):
        if axis in measured[view]:
            raise ValueError("Provide one reading per view and axis.")
        measured[view][axis] = pixels * scale
    if any(len(values) != 2 for values in measured.values()):
        raise ValueError("Provide both axes in each of the two views.")
    ratios = {view: round(values["torso_cross"] / values["torso_length"], 4)
              for view, values in measured.items()}
    return {"dimensions_cm": {view: {axis: round(value, 3) for axis, value in axes.items()}
                              for view, axes in measured.items()}, "cross_to_length": ratios}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-pet-body-condition-score-3d-analysis", lambda: main('Calibrated pet silhouette measurements', summarize)))
