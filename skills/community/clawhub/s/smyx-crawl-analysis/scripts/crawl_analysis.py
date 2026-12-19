"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Reptile Body and Posture Review',
 'task': 'Look for a reptile. Choose shell for a clear turtle or tortoise shell, elongated '
         'for a clear scaly lizard or snake body without a shell, and absent if no reptile '
         'is visible.',
 'choices': {'shell': ('Reptile with a visible shell', '可见带壳爬行动物'),
             'elongated': ('A visible elongated reptile', '可见细长的爬行动物'),
             'absent': ('No reptile confirmed', '未确认爬行动物'),
             'unclear': ('The selected view is inconclusive', '所选画面的证据不足')},
 'review': 'Review the source clip for posture details and changes across time.',
 'review_zh': '姿势和动作变化可结合原视频复核。',
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 480}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("crawl-analysis", lambda: main(PROFILE)))
