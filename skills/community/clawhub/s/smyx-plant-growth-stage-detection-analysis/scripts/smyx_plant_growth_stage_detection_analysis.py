"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Plant Flower and Fruit Visibility',
 'task': 'Select visible_fruit if a developed fruit body is clearly visible, even with '
         'foliage. If no fruit is visible select flower for recognizable open petals. If '
         'only a leafy nonflowering plant can be seen select leaves. Do not infer unseen '
         'roots, dates or seed species.',
 'choices': {'visible_fruit': ('A developed fruit is visible', '可见明显果实'),
             'flower': ('An open flower is visible', '可见开放花朵'),
             'leaves': ('Leaf growth is visible', '可见叶丛或萌发画面'),
             'unclear': ('The selected view is inconclusive', '所选画面证据不足')},
 'review': 'Use the returned sampling offsets to compare the clearly visible stages in the original clip.',
 'review_zh': '完整生长阶段请对照同株不同日期的画面。',
 'region': False,
 'allow_photo': True,
 'single_frame': False,
 'analysis': 'search',
 'photo_edge': 640,
 'video_edge': 512}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-plant-growth-stage-detection-analysis", lambda: main(PROFILE)))
