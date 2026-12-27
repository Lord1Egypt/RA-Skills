"""Orchid Growth Feature Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Orchid Growth Feature Review',
 'task': 'Check for open orchid flowers, visible buds without open flowers, or leaves only.',
 'choices': {'open_flowers': ('Open flowers visible', '可见开放花朵'),
             'buds': ('Unopened flower buds visible', '可见未开花苞'),
             'leaves': ('Leaves visible', '可见叶片'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Compare dated images for growth rate and changes.',
 'review_zh': '生长速度与变化请用带日期的连续照片复核。',
 'allow_photo': True,
 'single_frame': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-orchid-growth-status-detection-analysis", lambda: main(PROFILE)))
