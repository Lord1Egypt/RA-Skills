"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Handheld Phone Contact Review',
 'task': 'Look for fingers or a hand physically carrying a familiar rectangular smartphone. '
         'A phone shown on a surface or a photo with no hand touching a phone does not count '
         'as held. Select held only when the actual grip is visible. Ignore screen content '
         'and identity.',
 'choices': {'held': ('A hand visibly holds a smartphone', '可见手部握持手机'),
             'no_contact': ('No clear hand-to-phone grip', '未见清楚的手持手机动作'),
             'unclear': ('The selected view is inconclusive', '所选画面证据不足')},
 'review': 'Use dated clips to review actual usage intervals.',
 'review_zh': '使用时长和行为频次请结合带时间的连续记录。',
 'region': False,
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 512}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("phone-usage-monitoring-analysis", lambda: main(PROFILE)))
