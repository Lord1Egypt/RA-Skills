"""Fruit Color Cue Review for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Fruit Color Cue Review',
 'task': 'Classify the visible fruit surface as mainly green, yellow, red, or visibly brown-spotted. A '
         'color is not a ripeness grade.',
 'choices': {'green': ('Mainly green fruit surface', '果皮以绿色为主'),
             'yellow': ('Mainly yellow fruit surface', '果皮以黄色为主'),
             'red': ('Mainly red fruit surface', '果皮以红色为主'),
             'brown_spots': ('Visible brown surface spots', '果皮可见褐色点状变化'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Cultivar, harvest maturity and measurement need manual reference.',
 'review_zh': '品种、采收成熟度和定量指标请另行核对。',
 'allow_photo': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-fruit-ripeness-grading-analysis", lambda: main(PROFILE)))
