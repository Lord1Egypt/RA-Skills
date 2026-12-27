"""Selected Region Pet Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Selected Region Pet Review',
 'task': 'Look at the crop only. Mark visible when a pet torso or head is clearly visible, partial '
         'when only a clearly identifiable body edge is visible, and absent when there is no animal in '
         'this area.',
 'choices': {'visible': ('Pet is visible in the selected region', '所选区域可见宠物'),
             'partial': ('A pet is partly visible in the region', '所选区域可见宠物的一部分'),
             'absent': ('No pet confirmed in the selected region', '所选区域未确认宠物'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Use additional frames to establish when an animal entered or left.',
 'review_zh': '进入或离开时间需结合连续画面复核。',
 'allow_photo': True,
 'single_frame': True,
 'region': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("pet-restricted-area-warning-analysis", lambda: main(PROFILE)))
