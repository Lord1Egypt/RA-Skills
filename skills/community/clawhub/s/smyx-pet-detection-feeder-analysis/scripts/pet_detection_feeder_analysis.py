"""Pet and Feeder View for user-selected local media."""

from skills.video_review_runtime.scripts.engine import main

PROFILE = {'title': 'Pet and Feeder View',
 'task': 'Report a pet at a visible bowl or feeder, a pet without a visible feeder, or a visible '
         'feeder alone. No device control.',
 'choices': {'pet_near_bowl': ('Pet visible beside a bowl or feeder', '可见宠物靠近食盆或喂食器'),
             'pet': ('Pet visible without a clear feeding station', '可见宠物，喂食设备不明'),
             'feeder': ('Bowl or feeder visible without a confirmed pet', '可见食盆或喂食器，未确认有宠物'),
             'unclear': ('Not clear from the provided image or frames', '所选画面证据不足')},
 'review': 'Confirm automatic feeding or food amounts from device records.',
 'review_zh': '自动投喂是否发生及食量需查设备记录。',
 'allow_photo': True,
 'single_frame': True}

if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("pet-detection-feeder-analysis", lambda: main(PROFILE)))
