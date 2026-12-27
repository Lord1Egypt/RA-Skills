"""Litter Box Surface Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Litter Box Surface Review',
 'task': 'Look for clearly distinct clumps or visible waste in litter. Use clear_litter for a visible '
         'largely uniform surface. Make no assessment of the pet.',
 'choices': {'visible_clumps': ('Distinct litter clumps visible', '可见猫砂结团'),
             'clear_litter': ('Litter surface visible with no distinct clump', '可见猫砂表面，未确认明显结团'),
             'surface_blocked': ('Litter view obstructed', '猫砂表面被遮挡'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Repeat under comparable illumination for a visual change record.',
 'review_zh': '变化记录需用相近角度和照明复核。',
 'allow_photo': True,
 'single_frame': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-pet-litter-box-waste-analysis", lambda: main(PROFILE)))
