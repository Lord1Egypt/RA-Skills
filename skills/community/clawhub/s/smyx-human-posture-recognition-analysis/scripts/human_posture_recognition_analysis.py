"""Visible Posture Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Visible Posture Review',
 'task': 'Check the angle of the torso against a visible floor or the upright image. Standing and '
         'walking have the head above the hips and the torso largely vertical; lying requires a body '
         'visibly supported along a horizontal surface. Choose unclear if the head and hips cannot '
         'both be located. Do not identify the person or infer health.',
 'choices': {'upright': ('Visible torso upright, including standing or walking', '可见身体直立，包括站立或行走'),
             'seated': ('Seated pose visible', '可见坐姿'),
             'lying': ('Lying pose visible', '可见躺卧姿态'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Clinical and safety assessments require qualified human review.',
 'review_zh': '照护与安全判断需人工核实。',
 'allow_photo': True,
 'single_frame': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("human-posture-recognition-analysis", lambda: main(PROFILE)))
