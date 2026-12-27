"""Review the selected local media."""

from skills.video_review_runtime.scripts.engine import main


PROFILE = {'title': 'Plant Leaf Mark Review',
 'task': 'Inspect only the visible leaf surface. Brown or black irregular spots or patches '
         'clearly contrasting with green leaf tissue count as spots. Clearly missing '
         'sections along margins count as holes. Use no_marks for a clearly visible green '
         'leaf without those markings.',
 'choices': {'spots': ('Contrasting spots or patches on a leaf', '叶片可见对比明显的斑点或斑块'),
             'holes': ('Visible missing leaf tissue', '叶片可见缺损'),
             'no_marks': ('No distinct spots or holes confirmed', '画面未确认明显斑痕或缺损'),
             'unclear': ('The selected view is inconclusive', '所选画面的证据不足')},
 'review': 'Compare a dated close-up from each side of the leaf before drawing any '
           'conclusions about its cause.',
 'review_zh': '从叶片正反两面补拍近照，并结合日期和田间情况复核。',
 'allow_photo': True,
 'single_frame': True,
 'photo_edge': 640,
 'video_edge': 480}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("plant-disease-recognition-analysis", lambda: main(PROFILE)))
