"""Plant Growth Observation for a user-selected local video."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Plant Growth Observation',
 'task': 'Select the clearest evidence of the most advanced visible feature. Choose seedling for '
         'small newly emerged plants and leaves for established foliage only.',
 'choices': {'shoot': ('New shoot visible', '可见新芽'),
             'seedling': ('Seedling visible', '可见幼苗'),
             'leaves': ('Leaves visible', '可见叶片'),
             'flowers': ('Flowers visible', '可见花'),
             'fruit': ('Fruit visible', '可见果实'),
             'unclear': ('Unclear in the sampled frames', '抽样画面证据不足')},
 'review': 'Confirm the full growth stage with continuous observations and species context.',
 'review_zh': '完整生长阶段需结合品种和连续记录复核。'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("plant-growth-stage-recognition-analysis", lambda: main(PROFILE)))
