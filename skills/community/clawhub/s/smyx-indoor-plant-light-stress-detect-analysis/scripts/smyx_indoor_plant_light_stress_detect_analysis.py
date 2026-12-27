"""Plant Illumination Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Plant Illumination Review',
 'task': 'Describe visible plant illumination: obvious strong shadow, obvious glare or relatively even '
         'lighting. Do not infer growing conditions from one picture.',
 'choices': {'shadow': ('Deep shadow visible near plant', '可见植物附近深阴影'),
             'glare': ('Strong highlights or glare visible', '可见强高光或反光'),
             'even': ('Fairly even lighting visible', '画面光照较均匀'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Determine light intensity or duration with a meter or time log.',
 'review_zh': '光照强度或时长需用传感器或连续记录核对。',
 'allow_photo': True,
 'single_frame': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-indoor-plant-light-stress-detect-analysis", lambda: main(PROFILE)))
