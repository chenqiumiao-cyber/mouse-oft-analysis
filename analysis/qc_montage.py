# -*- coding: utf-8 -*-
"""Build a QC contact sheet (6 time points) with tracked body centres."""
import os

import cv2
import numpy as np
import pandas as pd

from common import OUT, VIDEO_DIR, imwrite_u

stem = "OFT_11"
video = os.path.join(VIDEO_DIR, f"{stem}.mp4")
outdir = os.path.join(OUT, stem)
df = pd.read_csv(os.path.join(outdir, "track.csv"))
cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

times = [10, 110, 230, 350, 470, 585]
tiles = []
for t in times:
    k = min(n - 1, int(t * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, fr = cap.read()
    if not ok:
        continue
    x, y = df.x_px[k], df.y_px[k]
    cv2.circle(fr, (int(x), int(y)), 30, (0, 0, 255), 3)
    cv2.drawMarker(fr, (int(x), int(y)), (0, 255, 255), cv2.MARKER_CROSS, 22, 2)
    small = cv2.resize(fr, (696, 432))
    cv2.putText(small, f"t={t}s", (10, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
    tiles.append(small)
cap.release()

rows = [np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)]
sheet = np.vstack(rows)
imwrite_u(os.path.join(outdir, "qc_sheet.png"), sheet)
print("saved", sheet.shape)
