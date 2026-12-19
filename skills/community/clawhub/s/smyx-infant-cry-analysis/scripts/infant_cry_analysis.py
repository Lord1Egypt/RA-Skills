"""Locate candidate crying sounds in selected audio."""
from skills.video_review_runtime.scripts.sound_classifier import main

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("infant-cry-analysis", lambda: main('Infant cry sound review', {'Baby cry, infant cry': 0.22})))
