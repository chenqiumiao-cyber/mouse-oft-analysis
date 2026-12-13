# -*- coding: utf-8 -*-
"""Determine the arena quadrilateral from the median background."""
import os

import cv2
import numpy as np

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(WS, "analysis", "probe")
bg = cv2.imread(os.path.join(OUT, "background.png"), cv2.IMREAD_GRAYSCALE)
print(bg.shape)


def save_png(path, img):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    with open(path, "wb") as f:
        f.write(buf.tobytes())


blur = cv2.GaussianBlur(bg, (31, 31), 0)
best = None
for lo, hi in [(88, 128), (92, 132), (95, 125), (85, 120)]:
    m = cv2.inRange(blur, lo, hi)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        print(lo, hi, "none")
        continue
    c = max(cnts, key=cv2.contourArea)
    area = cv2.contourArea(c)
    x, y, w, h = cv2.boundingRect(c)
    print(f"range {lo}-{hi}: area={area:.0f} bbox=({x},{y},{w},{h})")
    if 100000 < area < 400000 and 400 < w < 650 and 350 < h < 550:
        best = c

if best is None:
    raise SystemExit("no arena found")

hull = cv2.convexHull(best)
peri = cv2.arcLength(hull, True)
for eps in (0.01, 0.02, 0.03, 0.05, 0.08):
    ap = cv2.approxPolyDP(hull, eps * peri, True)
    print("eps", eps, "n", len(ap), ap.reshape(-1, 2).tolist())

ap = cv2.approxPolyDP(hull, 0.02 * peri, True)
vis = cv2.cvtColor(bg, cv2.COLOR_GRAY2BGR)
cv2.drawContours(vis, [best], -1, (0, 255, 0), 2)
cv2.drawContours(vis, [ap], -1, (0, 0, 255), 3)
for p in ap.reshape(-1, 2):
    cv2.circle(vis, tuple(int(v) for v in p), 7, (255, 0, 0), -1)
save_png(os.path.join(OUT, "arena_poly.png"), vis)
print("corners", ap.reshape(-1, 2).tolist())
