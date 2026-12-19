"""Aquarium Scene Review for a user-selected local video."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Aquarium Scene Review',
 'task': 'Look for fish and aquatic vegetation in the tank. Algae tint or reflections alone do not '
         'prove plants.',
 'choices': {'fish_and_plants': ('Fish and aquatic vegetation visible', '可见鱼和水草'),
             'fish': ('Fish visible', '可见鱼'),
             'plants': ('Aquatic vegetation visible', '可见水草'),
             'unclear': ('Unclear in the sampled frames', '抽样画面证据不足')},
 'review': 'Water quality, temperature and details hidden by reflections require separate evidence.',
 'review_zh': '水质、水温和反光遮挡处需另行核对。'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("aquarium-analysis", lambda: main(PROFILE)))
