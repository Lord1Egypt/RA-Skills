"""Pet Grooming Appearance Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Pet Grooming Appearance Review',
 'task': 'Describe visible loose fur, smooth coat surface or a grooming brush contacting the coat. Do '
         'not infer grooming success from a single frame.',
 'choices': {'brushing': ('Grooming brush visibly in contact with the coat', '可见梳具接触被毛'),
             'loose_fur': ('Loose fur visible', '可见浮毛'),
             'smooth_coat': ('Coat surface visibly even', '可见被毛表面较平整'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Use comparable before and after views to assess changes.',
 'review_zh': '效果需由角度一致的前后画面对照。',
 'allow_photo': True,
 'single_frame': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-grooming-effect-assessment-analysis", lambda: main(PROFILE)))
