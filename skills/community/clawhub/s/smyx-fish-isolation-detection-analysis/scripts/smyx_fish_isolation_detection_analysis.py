"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Fish Grouping View Review',
 'task': 'Count only clearly visible distinct fish silhouettes in this single view. Mark a '
         'single fish, more than one fish, or no fish. Ignore reflections, plants, and '
         'illustrations.',
 'choices': {'one': ('One clear fish silhouette', '一条鱼的轮廓清晰可见'),
             'group': ('More than one clear fish silhouette', '同一画面可见多条鱼'),
             'none': ('No fish silhouette confirmed', '未确认鱼的轮廓'),
             'unclear': ('The selected view is inconclusive', '所选画面的证据不足')},
 'review': 'Use continuous views of the whole tank to determine whether one fish stays '
           'apart.',
 'review_zh': '是否持续离群需要结合覆盖整个鱼缸的连续画面。',
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 480}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-fish-isolation-detection-analysis", lambda: main(PROFILE)))
