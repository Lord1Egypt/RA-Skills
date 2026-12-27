"""Review temperature and humidity against operator-provided bands."""
from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--temp-low", required=True, type=bounded(-80, 100))
    parser.add_argument("--temp-high", required=True, type=bounded(-80, 100))
    parser.add_argument("--rh-low", required=True, type=bounded(0, 100))
    parser.add_argument("--rh-high", required=True, type=bounded(0, 100))


def summarize(path, temp_low, temp_high, rh_low, rh_high):
    if temp_low >= temp_high or rh_low >= rh_high:
        raise ValueError("Set each lower limit below its upper limit.")
    rows = ordered_records(path, {"elapsed_min": bounded(0, 1e8), "temperature_c": bounded(-80, 100),
                                  "relative_humidity_pct": bounded(0, 100)})
    times, temperatures, humidities = zip(*rows)
    excursions = []
    for time, temperature, humidity in rows:
        labels = []
        if not temp_low <= temperature <= temp_high:
            labels.append("temperature")
        if not rh_low <= humidity <= rh_high:
            labels.append("relative_humidity")
        if labels:
            excursions.append({"elapsed_min": time, "temperature_c": temperature,
                               "relative_humidity_pct": humidity, "outside": labels})
    return {"observations": len(times), "temperature_min_c": min(temperatures),
            "temperature_max_c": max(temperatures), "relative_humidity_min_pct": min(humidities),
            "relative_humidity_max_pct": max(humidities), "outside_band_count": len(excursions),
            "first_outside_samples": excursions[:20]}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-greenhouse-climate-plant-feedback-analysis", lambda: main('Greenhouse climate readings', summarize, configure=configure)))
