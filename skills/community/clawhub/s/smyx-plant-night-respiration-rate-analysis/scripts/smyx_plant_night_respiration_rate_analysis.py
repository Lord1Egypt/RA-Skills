"""Calculate the change in measured CO₂ relative to a blank chamber."""
from skills.video_review_runtime.scripts.measurements import bounded, main
from skills.video_review_runtime.scripts.time_records import ordered_records


def summarize(path):
    ppm = bounded(0, 1e6)
    rows = ordered_records(path, {"elapsed_s": bounded(0, 1e8), "plant_co2_ppm": ppm, "blank_co2_ppm": ppm})
    first, last = rows[0], rows[-1]
    seconds = last[0] - first[0]
    if seconds < 1:
        raise ValueError("Provide paired measurements spanning at least one second.")
    minutes = seconds / 60
    plant_delta = last[1] - first[1]
    blank_delta = last[2] - first[2]
    corrected = plant_delta - blank_delta
    return {"reading_pairs": len(rows), "minutes": round(minutes, 6),
            "plant_delta_ppm": round(plant_delta, 6), "blank_delta_ppm": round(blank_delta, 6),
            "control_adjusted_delta_ppm": round(corrected, 6),
            "control_adjusted_ppm_per_min": round(corrected / minutes, 6)}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-plant-night-respiration-rate-analysis", lambda: main('Control-adjusted plant chamber CO₂ trend', summarize)))
