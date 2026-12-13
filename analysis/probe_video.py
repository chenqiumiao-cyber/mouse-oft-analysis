# -*- coding: utf-8 -*-
"""Probe the open-field video: dump sample frames and basic stats."""
import sys
import os

import cv2
import numpy as np

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO = os.path.join(WS, "旷场视频", "OFT_11.mp4")
OUT = os.path.join(WS, "analysis", "probe")
os.makedirs(OUT, exist_ok=True)


def save_png(path, img):
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError(f"encode failed: {path}")
    with open(path, "wb") as f:
        f.write(buf.tobytes())


cap = cv2.VideoCapture(VIDEO)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
print(f"frames={n} fps={fps} size={cap.get(3)}x{cap.get(4)}")

idxs = [0, 1500, 3000, 4500, 6000, 7500, 9000, 10500, 12000, 13500, 15000]
thumbs = []
for i in idxs:
    cap.set(cv2.CAP_PROP_POS_FRAMES, min(i, n - 1))
    ok, fr = cap.read()
    if not ok:
        continue
    save_png(os.path.join(OUT, f"f{i:05d}.png"), fr)
    small = cv2.resize(fr, (464, 288))
    cv2.putText(small, f"t={i/fps:.0f}s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    thumbs.append(small)

rows = []
for r in range(0, len(thumbs), 4):
    row = thumbs[r:r + 4]
    while len(row) < 4:
        row.append(np.zeros_like(thumbs[0]))
    rows.append(np.hstack(row))
sheet = np.vstack(rows)
save_png(os.path.join(OUT, "contact_sheet.png"), sheet)
print("sheet", sheet.shape)
cap.release()
