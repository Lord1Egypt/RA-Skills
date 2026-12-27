"""Visible Flower and Fruit Set Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Visible Flower and Fruit Set Review',
 'task': 'Pick flowers_visible, attached_fruit or both based on clearly visible plant organs. Do not '
         'calculate a fruit-set rate.',
 'choices': {'flowers_visible': ('Plant flowers visible', '可见花朵'),
             'attached_fruit': ('Fruit attached to the plant visible', '可见仍挂在植株上的果实'),
             'both': ('Both flowers and attached fruit visible', '可见花朵和挂牌果实'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'A meaningful fruit-set percentage needs time-linked counts for the same flowers.',
 'review_zh': '坐果比例需要同一批花的连续计数记录。',
 'allow_photo': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-flowering-fruit-set-rate-analysis-analysis", lambda: main(PROFILE)))
