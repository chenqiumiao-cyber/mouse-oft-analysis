# -*- coding: utf-8 -*-
"""Animated GIF of the trajectory being drawn over time."""
import os
import sys

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from common import OUT, WS

STEM = sys.argv[1] if len(sys.argv) > 1 else "OFT_11"
SPEEDUP = int(sys.argv[2]) if len(sys.argv) > 2 else 12
SIZE = 460
DUR_MS = 125          # 8 fps

df = pd.read_csv(os.path.join(OUT, STEM, "track.csv"))
d = df.reset_index(drop=True)
x = (d.x_arena.values * (SIZE - 60) + 30).astype(int)
y = ((1 - d.y_arena.values) * (SIZE - 60) + 30).astype(int)

base = Image.new("RGB", (SIZE, SIZE), "white")
dr = ImageDraw.Draw(base)
dr.rectangle([30, 30, SIZE - 30, SIZE - 30], outline=(20, 20, 20), width=3)
for g in (0.125, 0.25, 0.5, 0.75, 0.875):
    c = (210, 210, 210)
    if g in (0.25, 0.75):
        c = (170, 200, 230)
    p = int(g * (SIZE - 60) + 30)
    dr.line([(p, 30), (p, SIZE - 30)], fill=c, width=1)
    dr.line([(30, p), (SIZE - 30, p)], fill=c, width=1)

frames = []
step = max(1, int(round(25 * SPEEDUP / 8)))     # source frames per animation frame
n_frames = len(d) // step
pts = [(x[i], y[i]) for i in range(0, len(d), step)]
for k in range(1, len(pts) + 1):
    img = base.copy()
    drw = ImageDraw.Draw(img)
    seg = pts[max(0, k - 1200):k]
    if len(seg) > 1:
        # colour ramps from blue (early) to red (late)
        for j in range(1, len(seg)):
            frac = (k - len(seg) + j) / len(pts)
            col = (int(60 + 195 * frac), int(90 + 40 * (1 - abs(frac - 0.5) * 2)), int(220 * (1 - frac)))
            drw.line([seg[j - 1], seg[j]], fill=col, width=2)
    drw.ellipse([pts[k - 1][0] - 6, pts[k - 1][1] - 6, pts[k - 1][0] + 6, pts[k - 1][1] + 6],
                fill=(230, 60, 50), outline=(0, 0, 0))
    t = d.time_s.values[min((k - 1) * step, len(d) - 1)]
    drw.text((36, 8), f"{STEM}   t = {t:5.0f} s", fill=(30, 30, 30))
    frames.append(img.quantize(colors=128))

out = os.path.join(OUT, STEM, "trajectory_animation.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=DUR_MS,
               loop=0, optimize=True)
print(out, f"{len(frames)} frames", f"{os.path.getsize(out)/1e6:.1f} MB")
