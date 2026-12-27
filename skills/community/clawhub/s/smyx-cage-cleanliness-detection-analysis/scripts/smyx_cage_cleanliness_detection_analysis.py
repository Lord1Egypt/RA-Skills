"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Animal Enclosure Bedding View',
 'task': 'Classify the visible ground inside a pet or poultry enclosure. Choose litter when '
         'floor is covered with clearly visible bedding, shavings, straw, or litter '
         'granules. Choose exposed when an enclosure floor can be seen with no clear '
         'bedding. Choose outside when the image shows an outdoor scene or clearly does not '
         'depict a pet enclosure. Do not guess hygiene or hidden contamination.',
 'choices': {'litter': ('Visible bedding or litter material', '可见垫料、木屑或颗粒基质'),
             'exposed': ('A visible exposed floor', '地面直接可见'),
             'outside': ('No useable enclosure-floor view', '画面无可用圈舍地面视图'),
             'unclear': ('The selected view is inconclusive', '所选画面证据不足')},
 'review': 'Check the enclosure directly for moisture, odor or cleaning needs.',
 'review_zh': '潮湿、气味或清理需求请到现场检查。',
 'region': False,
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 512}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-cage-cleanliness-detection-analysis", lambda: main(PROFILE)))
