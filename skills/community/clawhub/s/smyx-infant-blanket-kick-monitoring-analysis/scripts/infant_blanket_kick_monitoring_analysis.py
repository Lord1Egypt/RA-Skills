"""Review the visibility of a user-selected cover marker."""
from skills.video_review_runtime.scripts.cover_marker import main

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("infant-blanket-kick-monitoring-analysis", lambda: main(motion=False)))
