# -*- coding: utf-8 -*-
"""Crop a region from a frame image (used to extract the problem slide).

Usage:
  python crop_frame.py <src.jpg>                          # print image dimensions only
  python crop_frame.py <src.jpg> <x0> <y0> <x1> <y1> <dest.jpg> [scale]

Coordinates are in ORIGINAL frame pixels. Video frames are typically 1920x1080;
images shown to the model may be displayed at a smaller scale, so NEVER estimate
coordinates from the displayed size -- run the no-arg form first to get true
dimensions, crop generously, Read the result, then refine.
"""
import sys
import cv2

src = sys.argv[1]
img = cv2.imread(src)
if img is None:
    print(f"cannot read: {src}")
    sys.exit(1)
h, w = img.shape[:2]
print(f"source: {w}x{h}")

if len(sys.argv) >= 7:
    x0, y0, x1, y1 = map(int, sys.argv[2:6])
    dest = sys.argv[6]
    scale = float(sys.argv[7]) if len(sys.argv) >= 8 else 2.0
    crop = img[y0:y1, x0:x1]
    if scale != 1.0:
        crop = cv2.resize(crop, (int(crop.shape[1] * scale), int(crop.shape[0] * scale)),
                          interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(dest, crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f"saved: {dest} {crop.shape[1]}x{crop.shape[0]}")
