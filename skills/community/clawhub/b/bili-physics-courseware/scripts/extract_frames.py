# -*- coding: utf-8 -*-
"""Extract distinct frames from a video: sample every N seconds, dedupe by histogram diff."""
import cv2
import numpy as np
import os
import sys

video_path = sys.argv[1]
out_dir = sys.argv[2]
interval = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
diff_thresh = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15

os.makedirs(out_dir, exist_ok=True)
cap = cv2.VideoCapture(video_path)
fps = cap.get(cv2.CAP_PROP_FPS)
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duration = total / fps if fps > 0 else 0
print(f"fps={fps:.2f} total_frames={total} duration={duration:.1f}s")

prev_hist = None
kept = []
t = 0.0
while t < duration:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, frame = cap.read()
    if not ok:
        t += interval
        continue
    # downscale + grayscale histogram for comparison
    small = cv2.resize(frame, (320, 180))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
    cv2.normalize(hist, hist)
    if prev_hist is None:
        sim = 0.0
    else:
        sim = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
    if sim < (1 - diff_thresh):
        fname = f"f_{int(t):04d}s.jpg"
        # keep full-res frame (video is 360p so keep as is, upscale x2 for readability)
        big = cv2.resize(frame, (frame.shape[1] * 2, frame.shape[0] * 2), interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(os.path.join(out_dir, fname), big, [cv2.IMWRITE_JPEG_QUALITY, 90])
        kept.append((int(t), fname, round(sim, 3)))
        prev_hist = hist
    t += interval
cap.release()
print(f"kept {len(kept)} frames:")
for k in kept:
    print(f"{k[0]}s {k[1]} corr={k[2]}")
