"""Pet Drinking Observation for a user-selected local video."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Pet Drinking Observation',
 'task': 'Look for a mouth at the water surface with a visible drinking action. A pet standing near '
         'a bowl does not confirm drinking.',
 'choices': {'drinking_visible': ('Pet drinking visibly', '可见宠物饮水'),
             'near_water': ('Pet near a water source', '可见宠物靠近水源'),
             'not_observed': ('Drinking not confirmed in sampled frames', '抽样画面未确认饮水动作'),
             'unclear': ('Unclear in the sampled frames', '抽样画面证据不足')},
 'review': 'An actual intake volume requires a scale or dispenser measurements.',
 'review_zh': '实际饮水量需秤重或设备计量。'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-pet-water-fountain-intake-analysis", lambda: main(PROFILE)))
