#!/usr/bin/env python3
"""Normalize a WeChat article cover image to exactly 1675x500px.

The target cover is a composite canvas: left 1175x500 for a 2.35:1 crop
and right 500x500 for a 1:1 crop. This script normalizes pixel size only;
the generation prompt or designer must preserve those crop-safe zones.

Usage:
    ensure_cover_size.py input.png output.png
    ensure_cover_size.py input.jpg output.png --width 1675 --height 500
"""

import argparse
from pathlib import Path

from PIL import Image, ImageOps


def normalize_cover(src, dst, width=1675, height=500):
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if Path(src).resolve() == Path(dst).resolve():
        raise ValueError("output must differ from input")
    image = Image.open(src)
    image = ImageOps.exif_transpose(image)
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGB")

    target_ratio = width / height
    source_ratio = image.width / image.height

    if source_ratio > target_ratio:
        new_width = int(image.height * target_ratio)
        left = (image.width - new_width) // 2
        image = image.crop((left, 0, left + new_width, image.height))
    elif source_ratio < target_ratio:
        new_height = int(image.width / target_ratio)
        top = (image.height - new_height) // 2
        image = image.crop((0, top, image.width, top + new_height))

    resample = getattr(Image, "Resampling", Image).LANCZOS
    image = image.resize((width, height), resample)

    out = Path(dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() in {".jpg", ".jpeg"} and image.mode == "RGBA":
        image = image.convert("RGB")
    fmt = {".png":"PNG",".jpg":"JPEG",".jpeg":"JPEG",".webp":"WEBP"}.get(out.suffix.lower())
    if not fmt:
        raise ValueError("Choose PNG, JPEG or WebP")
    with out.open("xb") as stream:
        image.save(stream, format=fmt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--width", type=int, default=1675)
    parser.add_argument("--height", type=int, default=500)
    args = parser.parse_args()
    normalize_cover(args.input, args.output, args.width, args.height)
    print(f"cover normalized: {args.output} ({args.width}x{args.height})")


if __name__ == "__main__":
    main()
