"""Visible Livestock Count for a user-selected local video."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Visible Livestock Count',
 'task': 'Count distinctly visible cattle, sheep, pigs or poultry in one representative frame. Do '
         'not sum counts across frames. Use unclear if individuals overlap substantially.',
 'choices': {'count_1': ('1 distinctly visible animals', '1 只清晰可见的畜禽'),
             'count_2': ('2 distinctly visible animals', '2 只清晰可见的畜禽'),
             'count_3': ('3 distinctly visible animals', '3 只清晰可见的畜禽'),
             'count_4': ('4 distinctly visible animals', '4 只清晰可见的畜禽'),
             'count_5': ('5 distinctly visible animals', '5 只清晰可见的畜禽'),
             'count_6_or_more': ('Six or more visible animals', '可见 6 只或以上畜禽'),
             'none_confirmed': ('No livestock confirmed in sampled view', '抽样画面未确认可见畜禽'),
             'unclear': ('Unclear in the sampled frames', '抽样画面证据不足')},
 'review': 'Occluded animals, duplicates across frames and totals require manual review.',
 'review_zh': '遮挡个体、跨帧去重及总数需人工复核。'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-livestock-counting-analysis", lambda: main(PROFILE)))
