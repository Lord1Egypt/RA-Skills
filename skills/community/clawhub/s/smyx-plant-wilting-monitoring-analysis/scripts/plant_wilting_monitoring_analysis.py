"""Plant Leaf Posture Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Plant Leaf Posture Review',
 'task': 'Review only the leaves in this crop. Compare the outline of the entire visible plant: many '
         'softened, rolled, downward-hanging leaf blades means drooping. Full open leaves with stable '
         'stems means supported. Do not guess watering needs or disease.',
 'choices': {'drooping': ('Many leaf blades visibly droop', '多片叶片可见下垂'),
             'supported': ('Leaf blades look open or supported', '叶片可见展开或保持支撑'),
             'mixed': ('Both upright and drooping leaf blades visible', '可见展开与下垂叶片'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Compare images from the same angle and time of day for changes.',
 'review_zh': '对比同一角度、相近时间拍摄的画面复核变化。',
 'allow_photo': True,
 'single_frame': True,
 'region': True,
 'photo_edge': 640}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("plant-wilting-monitoring-analysis", lambda: main(PROFILE)))
