"""Selected Region Figure Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Selected Region Figure Review',
 'task': 'Check only what is inside this crop. Detect a human-shaped figure including a mannequin, '
         'statue or person. Choose absent when the crop is clearly empty of any human-shaped figure. '
         'Ignore identities, age and physical attributes.',
 'choices': {'visible': ('A human-shaped figure is visible', '可见人形轮廓'),
             'absent': ('No human-shaped figure confirmed', '未确认人形轮廓'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Use the original footage to confirm a detection.',
 'review_zh': '请回看原片复核所选区域。',
 'allow_photo': True,
 'single_frame': True,
 'region': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("human-detection-analysis", lambda: main(PROFILE)))
