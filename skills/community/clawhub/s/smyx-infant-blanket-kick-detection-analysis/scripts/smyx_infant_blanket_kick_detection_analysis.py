"""Review large changes in location of a user-selected cover marker."""
from skills.video_review_runtime.scripts.cover_marker import main

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-infant-blanket-kick-detection-analysis", lambda: main(motion=True)))
