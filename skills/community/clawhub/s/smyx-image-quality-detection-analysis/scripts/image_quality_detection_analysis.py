"""Image Exposure Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Image Exposure Review',
 'task': '',
 'choices': {'mostly_dark': ('Most sampled pixels are dark', '抽样像素大部分偏暗'),
             'mostly_bright': ('Most sampled pixels are bright', '抽样像素大部分偏亮'),
             'mixed_exposure': ('Neither extreme dominates all samples', '抽样画面未普遍偏暗或偏亮'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Use the per-frame brightness and pixel fractions alongside the original scene.',
 'review_zh': '请结合原画面核对逐帧平均亮度与亮暗像素占比。',
 'allow_photo': True,
 'analysis': 'exposure'}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("image-quality-detection-analysis", lambda: main(PROFILE)))
