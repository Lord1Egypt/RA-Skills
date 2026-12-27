"""Measure blue-flame-colored pixels in a user-selected gas burner view."""

import base64
import io

from PIL import Image

from skills.video_review_runtime.scripts.engine import main


PROFILE = {"title": "Gas Burner Blue Color Review", "allow_photo": True, "region": True,
           "photo_edge": 640, "preserve_aspect": False}


def blue_fraction(encoded):
    with Image.open(io.BytesIO(base64.b64decode(encoded))) as image:
        pixels = image.convert("HSV")
        hues, saturations, values = (channel.tobytes() for channel in pixels.split())
        count = sum(138 <= hue <= 183 and saturation >= 86 and value >= 100
                    for hue, saturation, value in zip(hues, saturations, values))
        return count / (pixels.width * pixels.height)


def observe(images):
    samples = [round(blue_fraction(image), 4) for image in images]
    return {"analysis_status": "reviewed", "blue_area_fraction": samples,
            "finding": "distinct_blue_area" if max(samples) >= .008 else "no_distinct_blue_area",
            "frames_sampled": len(images),
            "review_zh": "蓝光也可能来自反射或指示灯。请回看所选灶头并现场确认开关与阀门状态。"}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-kitchen-stove-left-on-detection-analysis", lambda: main(PROFILE, observer=observe)))
