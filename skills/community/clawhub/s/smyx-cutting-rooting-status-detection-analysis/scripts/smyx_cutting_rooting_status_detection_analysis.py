"""Cutting Root Visibility Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Cutting Root Visibility Review',
 'task': 'Look at the stems in water or around their cut ends. Choose roots if branching thin strands '
         'extend from lower stems; choose no_roots if the cut ends are clearly visible with no '
         'strands; choose obscured if the lower stems cannot be seen.',
 'choices': {'roots': ('Root-like strands visible at the lower stem', '插条下部可见须状根系'),
             'no_roots': ('Bare stem ends and no clear roots', '可见茎端，未确认根系'),
             'obscured': ('The lower stems are obscured', '插条下部被遮挡'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Use consistent dated views to track growth or readiness for transplanting.',
 'review_zh': '采用可对比的带日期画面复核生长变化和移栽条件。',
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-cutting-rooting-status-detection-analysis", lambda: main(PROFILE)))
