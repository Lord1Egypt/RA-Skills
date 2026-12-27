"""Mark plausible laughs and crying sounds for playback review."""
from skills.video_review_runtime.scripts.sound_classifier import main

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-vocal-emotion-classification-analysis", lambda: main('Laughter and crying sound review', {'Laughter': 0.24, 'Crying, sobbing': 0.25, 'Baby cry, infant cry': 0.3})))
