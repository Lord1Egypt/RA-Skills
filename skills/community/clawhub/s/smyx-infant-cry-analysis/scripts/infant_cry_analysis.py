"""Locate candidate crying sounds in selected audio."""
from skills.video_review_runtime.scripts.sound_classifier import main

if __name__ == "__main__":
    raise SystemExit(main("Infant cry sound review", {"Baby cry, infant cry": 0.22}))
