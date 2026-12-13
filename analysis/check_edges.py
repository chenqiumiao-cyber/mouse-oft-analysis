# -*- coding: utf-8 -*-
"""Check the first / last seconds of a video for experimenter-hand contamination."""
import os
import sys

import cv2
import numpy as np

from common import VIDEO_DIR, imwrite_u

vid = sys.argv[1] if len(sys.argv) > 1 else os.path.join(VIDEO_DIR, "OFT_11.mp4")
tag = os.path.splitext(os.path.basename(vid))[0]
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis", "probe")
os.makedirs(out, exist_ok=True)

cap = cv2.VideoCapture(vid)
fps = cap.get(cv2.CAP_PROP_FPS)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))


def sheet(times):
    tiles = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(min(n - 1, t * fps)))
        ok, fr = cap.read()
        if not ok:
            continue
        small = cv2.resize(fr, (464, 288))
        cv2.putText(small, f"t={t:.0f}s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        tiles.append(small)
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]
    return np.vstack(rows)


imwrite_u(os.path.join(out, f"{tag}_start.png"), sheet([0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20]))
imwrite_u(os.path.join(out, f"{tag}_end.png"), sheet([590, 594, 597, 600, 602, 604, 606, 608, 609]))
cap.release()
print("ok")
