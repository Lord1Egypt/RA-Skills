"""Summarize already recorded scores from a single consistent scale."""

from statistics import median

from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def configure(parser):
    parser.add_argument("--scale-min", type=bounded(0, 1000), required=True)
    parser.add_argument("--scale-max", type=bounded(1, 1000), required=True)


def summarize(source, *, scale_min, scale_max):
    if scale_min >= scale_max:
        raise ValueError("The lower score bound must be below the upper bound.")
    rows = ordered_records(source, {"time_h": bounded(0, 876000), "score": bounded(scale_min, scale_max)})
    scores = [value for _, value in rows]
    difference = scores[-1] - scores[0]
    return {
        "observations": len(rows),
        "elapsed_h": round(rows[-1][0] - rows[0][0], 3),
        "first_score": scores[0],
        "latest_score": scores[-1],
        "median_score": median(scores),
        "score_change": round(difference, 3),
        "change_pct_of_scale": round(100 * difference / (scale_max - scale_min), 3),
    }


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("psychological-stress-assessment-analysis", lambda: main('Self-reported score trend review', summarize, configure=configure)))
