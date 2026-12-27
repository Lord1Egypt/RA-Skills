"""Compute a yield baseline from measured harvest seasons."""
from statistics import median

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--lookback-seasons", type=bounded(3, 50, int), default=5)
    parser.add_argument("--harvest-area-ha", type=bounded(0.000001, 1e9))


def summarize(path, lookback_seasons, harvest_area_ha):
    fields = {"year": bounded(1, 9998, int), "yield_t_ha": bounded(0, 1e4)}
    seasons = ordered_records(path, fields, minimum=3)[-lookback_seasons:]
    yields = [value for _, value in seasons]
    baseline = median(yields)
    summary = {"seasons": [year for year, _ in seasons], "baseline_t_ha": round(baseline, 6),
               "observed_min_t_ha": min(yields), "observed_max_t_ha": max(yields)}
    if harvest_area_ha is not None:
        summary["harvest_area_ha"] = harvest_area_ha
        summary["reference_harvest_t"] = round(baseline * harvest_area_ha, 6)
    return summary


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-crop-yield-prediction-analysis", lambda: main('Measured crop yield baseline', summarize, configure=configure)))
