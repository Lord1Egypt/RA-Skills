"""Measure visibly green coverage in a user-selected turf region."""

from skills.video_review_runtime.scripts.engine import main
from skills.video_review_runtime.scripts.measure import green_distribution


PROFILE = {"title": "Turf Green Cover Measurement", "allow_photo": True, "region": True,
           "photo_edge": 640, "preserve_aspect": False}


def observe(images):
    return {"analysis_status": "reviewed", "frames_sampled": len(images),
            "green_area_fraction": [green_distribution(image)["green_area_fraction"] for image in images],
            "review_zh": "使用选定草坪区域。阴影、其他绿叶和相机白平衡都会影响测量。"}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-lawn-health-assessment-analysis", lambda: main(PROFILE, observer=observe)))
