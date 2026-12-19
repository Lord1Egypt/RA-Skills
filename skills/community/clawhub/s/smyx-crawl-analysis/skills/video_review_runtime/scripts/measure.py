"""Measurements for selected image regions and fixed-camera clips."""

import base64
import io

from PIL import Image, ImageChops


def decoded_rgb(encoded):
    with Image.open(io.BytesIO(base64.b64decode(encoded))) as image:
        return image.convert("RGB")


def green_distribution(encoded):
    with decoded_rgb(encoded) as frame:
        red, green, blue = (channel.tobytes() for channel in frame.split())
        green_count = 0
        sum_y = 0
        for offset, (r, g, b) in enumerate(zip(red, green, blue)):
            if g >= 45 and g >= r + 12 and g >= b + 12:
                green_count += 1
                sum_y += offset // frame.width
        coverage = round(green_count / (frame.width * frame.height), 4)
        center = round((sum_y / green_count + 0.5) / frame.height, 4) if green_count else None
        return {"green_area_fraction": coverage, "vertical_green_centroid": center}


def movement_heatmap(images, grid_size=4):
    accumulated = [0] * (grid_size * grid_size)
    previous = None
    comparisons = 0
    totals = None
    for encoded in images:
        with decoded_rgb(encoded) as frame:
            current = frame.convert("L")
        if previous is not None:
            if totals is None:
                totals = [0] * len(accumulated)
            with ImageChops.difference(previous, current) as difference:
                for offset, change in enumerate(difference.tobytes()):
                    row, col = divmod(offset, current.width)
                    cell = (row * grid_size // current.height) * grid_size + col * grid_size // current.width
                    totals[cell] += 1
                    if change >= 24:
                        accumulated[cell] += 1
            comparisons += 1
            previous.close()
        previous = current
    if previous is not None:
        previous.close()
    return {"heatmap": [
                [round(accumulated[i] / totals[i], 4) if totals else None
                 for i in range(start, start + grid_size)]
                for start in range(0, len(accumulated), grid_size)],
            "frame_pairs": comparisons}
