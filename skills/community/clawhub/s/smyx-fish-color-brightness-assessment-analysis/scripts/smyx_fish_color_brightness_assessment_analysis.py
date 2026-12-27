"""Fish Color Appearance for a user-selected local video."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Fish Color Appearance',
 'task': 'Judge the fish body in the footage. Identify whether color is visible or whether lighting '
         'and reflections obscure it.',
 'choices': {'color_visible': ('Fish body coloration visible', '可见鱼体颜色'),
             'lighting_limited': ('Lighting or reflections limit color review', '照明或反光限制颜色观察'),
             'fish_unconfirmed': ('No clear view of the fish body', '缺少清晰鱼体画面'),
             'unclear': ('Unclear in the sampled frames', '抽样画面证据不足')},
 'review': 'Compare color under consistent lighting and use a reference for measurement.',
 'review_zh': '跨时段比对需保持照明一致，定量需参照物。'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-fish-color-brightness-assessment-analysis", lambda: main(PROFILE)))
