"""Compare plant lab measurements with supplied assay reference bands."""
import re

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of, records


def symbol(text):
    if not re.fullmatch(r"[A-Z][a-z]?", text):
        raise ValueError("Use the element symbol printed on the assay.")
    return text


def summarize(path):
    number = bounded(0, 1e9)
    rows = records(path, {"element": symbol, "unit": one_of("mg/kg", "g/kg", "percent"),
                          "measured": number, "reference_min": number, "reference_max": number},
                   numeric_only=False)
    output = {}
    for element, unit, value, lower, upper in rows:
        if element in output or lower > upper or (unit == "percent" and max(value, upper) > 100):
            raise ValueError("Check for duplicate elements, reversed reference bands and percent units.")
        edge = min(max(value, lower), upper)
        output[element] = {"unit": unit, "measured": value, "signed_deviation": round(value - edge, 6),
                           "within_supplied_band": lower <= value <= upper}
    return {"assays": output}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("plant-nutrition-diagnosis-analysis", lambda: main('Plant tissue assay comparison', summarize)))
