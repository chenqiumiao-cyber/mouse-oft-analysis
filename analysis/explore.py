# -*- coding: utf-8 -*-
"""Explore intensity statistics and arena geometry for the OFT videos."""
import os
import sys

import cv2
import numpy as np

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO = os.path.join(WS, "旷场视频", "OFT_11.mp4")
OUT = os.path.join(WS, "analysis", "probe")


def save_png(path, img):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    with open(path, "wb") as f:
        f.write(buf.tobytes())


cap = cv2.VideoCapture(VIDEO)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

samples = []
for i in range(0, n, 50):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    ok, fr = cap.read()
    if ok:
        samples.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
stack = np.stack(samples)
bg = np.median(stack, axis=0).astype(np.uint8)
print("samples", len(samples), "bg stats", bg.min(), bg.max(), np.percentile(bg, [5, 50, 95]))

save_png(os.path.join(OUT, "background.png"), bg)

# histogram of background
hist = np.bincount(bg.ravel(), minlength=256)
print("hist peaks:", sorted(range(256), key=lambda v: -hist[v])[:8])

# arena: bright region
blur = cv2.GaussianBlur(bg, (9, 9), 0)
for t in (110, 130, 150):
    m = (blur > t).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        print(t, "no contour")
        continue
    c = max(cnts, key=cv2.contourArea)
    area = cv2.contourArea(c)
    x, y, w, h = cv2.boundingRect(c)
    print(f"t={t} area={area:.0f} bbox={x},{y},{w},{h}")

# choose t=130 and approximate polygon
m = (blur > 130).astype(np.uint8) * 255
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
c = max(cnts, key=cv2.contourArea)
peri = cv2.arcLength(c, True)
for eps in (0.01, 0.02, 0.03, 0.05):
    ap = cv2.approxPolyDP(c, eps * peri, True)
    print("eps", eps, "pts", len(ap), ap.reshape(-1, 2).tolist() if len(ap) <= 8 else "")

vis = cv2.cvtColor(bg, cv2.COLOR_GRAY2BGR)
cv2.drawContours(vis, [c], -1, (0, 0, 255), 3)
for p in cv2.approxPolyDP(c, 0.02 * peri, True).reshape(-1, 2):
    cv2.circle(vis, tuple(p), 8, (0, 255, 0), -1)
save_png(os.path.join(OUT, "arena_debug.png"), vis)

# look at a frame with mouse to measure blob size
for idx in (1500, 6000, 12000):
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, fr = cap.read()
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    diff = bg.astype(np.int16) - g.astype(np.int16)
    fg = (diff > 40).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:3]
    print("frame", idx, "areas", [round(cv2.contourArea(cc)) for cc in cnts])
    vis2 = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)
    cv2.drawContours(vis2, cnts, -1, (0, 255, 0), 2)
    save_png(os.path.join(OUT, f"fg_{idx}.png"), vis2)
cap.release()
