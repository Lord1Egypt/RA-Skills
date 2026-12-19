"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Litter Tray Occupancy View',
 'task': 'Assume the user has selected the physical tray entrance or interior. Detect only a '
         'distinct visible cat, with fur, head, torso, or a clear connected body segment '
         'inside this selected region. If no cat is visible in the crop and the floor or '
         'litter is clearly visible, choose empty. If the region is ambiguous, choose '
         'unclear. Food and equipment are not an animal.',
 'choices': {'occupied': ('A cat is visible inside the tray', '猫在可见猫砂盆内'),
             'empty': ('No cat visible in the clear tray', '可见猫砂盆内未见猫'),
             'no_tray': ('No litter tray confirmed', '画面未确认猫砂盆'),
             'unclear': ('The selected view is inconclusive', '所选画面证据不足')},
 'review': 'Use dated sequential observations to review time spent in the tray.',
 'review_zh': '使用频次和时长请结合连续时间记录。',
 'region': True,
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 512}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-litter-box-usage-monitor-analysis", lambda: main(PROFILE)))
