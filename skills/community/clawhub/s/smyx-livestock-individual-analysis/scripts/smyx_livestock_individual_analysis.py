"""Review a livestock outline inside a user-selected region."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Selected Livestock Outline Review',
 'task': 'Examine the designated crop only for an animal-shaped body of cattle or other livestock. '
         'Mark visible if a single animal has a clear body outline, partial if only a cropped or '
         'occluded animal part is visible, and absent if the selected view contains no livestock.',
 'choices': {'visible': ('Livestock outline visible in the selected area', '所选区域可见一只畜禽的轮廓'),
             'partial': ('Only part of the animal is visible', '所选区域仅可见畜禽局部轮廓'),
             'absent': ('No livestock outline confirmed', '所选区域未确认畜禽轮廓'),
             'unclear': ('Outline cannot be verified', '所选区域证据不足')},
 'review': 'Select separate regions to review foreground and background animals individually.',
 'review_zh': '分别选取前景和背景区域，逐一核对轮廓。',
 'region': True,
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 640}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-livestock-individual-analysis", lambda: main(PROFILE)))
