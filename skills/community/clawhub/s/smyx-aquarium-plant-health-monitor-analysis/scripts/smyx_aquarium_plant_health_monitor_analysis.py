"""Aquarium Plant Appearance for a user-selected local video."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Aquarium Plant Appearance',
 'task': 'Look for aquatic leaves. Only select discoloration when distinct pale or brown areas are '
         'visible on a leaf.',
 'choices': {'green_leaves': ('Green underwater leaves visible', '可见绿色水草叶片'),
             'discoloration': ('Uneven leaf coloring visible', '可见叶片颜色不均'),
             'obscured': ('Aquatic plants partly obscured', '水草部分被遮挡'),
             'unclear': ('Unclear in the sampled frames', '抽样画面证据不足')},
 'review': 'Confirm water conditions and the cause of any color changes separately.',
 'review_zh': '水质与颜色变化原因需另行核对。'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-aquarium-plant-health-monitor-analysis", lambda: main(PROFILE)))
