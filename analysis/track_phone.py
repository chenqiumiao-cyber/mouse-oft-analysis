# -*- coding: utf-8 -*-
"""Track the black mouse in the phone video (red-walled arena, white floor).

The camera is fixed and the arena is white-on-red, so the animal is segmented
per frame by brightness (no background model, robust to the camera's small
jitter).  Output schema matches track_oft.py so analyze.py / report.py can be
reused.
"""
import argparse
import os

import cv2
import numpy as np
import pandas as pd

from common import ARENA_CM, OUT, imwrite_u, save_json, smooth_track

VIDEO = r"C:\Users\qiumin\Pictures\Camera Roll\WIN_20261115_11_00_11_Pro.mp4"
SCALE = 0.5
# arena rectangle in half-resolution pixels (inner face of the red walls)
L, R, T, B = 180, 710, 12, 540
THR = 85          # HSV V threshold: black fur ~20-60, red wall ~130-200
MIN_AREA = 200
MAX_AREA = 40000
MAX_STEP = 70


def detect(gray_v, roi, pred):
    m = ((gray_v < THR) & roi).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    nlab, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
    best = None
    for i in range(1, nlab):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < MIN_AREA or area > MAX_AREA:
            continue
        cx, cy = cents[i]
        dist = 0.0 if pred is None else float(np.hypot(cx - pred[0], cy - pred[1]))
        if pred is not None and dist > MAX_STEP:
            continue
        score = dist + max(0, 800 - area) * 0.2 + max(0, area - 9000) * 0.05
        if best is None or score < best[0]:
            best = (score, i, dist, area)
    if best is None:
        return None
    _, i, dist, area = best
    comp = (lab == i).astype(np.uint8)
    core = cv2.morphologyEx(comp, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    if core.sum() < 60:
        core = comp
    ys, xs = np.nonzero(core)
    return (float(xs.mean()), float(ys.mean()), area, dist)


def track(video, outdir):
    os.makedirs(outdir, exist_ok=True)
    cap = cv2.VideoCapture(video)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    hw, hh = int(round(1920 * SCALE)), int(round(1080 * SCALE))
    roi = np.zeros((hh, hw), np.uint8)
    cv2.rectangle(roi, (L - 15, T - 15), (R + 15, B), 1, -1)

    xs = np.full(n, np.nan); ys = np.full(n, np.nan)
    areas = np.zeros(n, np.int32); valid = np.zeros(n, bool)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    pred = None; hist = []; misses = 0
    for k in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        small = cv2.resize(fr, (hw, hh), interpolation=cv2.INTER_AREA)
        v = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[:, :, 2]
        res = detect(v, roi, pred)
        if res is not None:
            cx, cy, area, dist = res
            xs[k], ys[k], areas[k] = cx, cy, area
            valid[k] = True
            misses = 0
            hist.append((cx, cy)); hist = hist[-8:]
            if len(hist) >= 4:
                vx = hist[-1][0] - hist[-4][0]; vy = hist[-1][1] - hist[-4][1]
                pred = (hist[-1][0] + 0.5 * vx, hist[-1][1] + 0.5 * vy)
            else:
                pred = (cx, cy)
        else:
            misses += 1
            pred = None if (misses > 15 or not hist) else hist[-1]
    cap.release()

    idx = np.arange(n)
    good = np.where(valid)[0]
    if len(good) < 50:
        raise RuntimeError(f"too few detections ({len(good)})")
    for arr in (xs, ys):
        arr[~valid] = np.interp(idx[~valid], good, arr[good])
    xs_s, ys_s, valid_s = smooth_track(xs, ys, valid, fps)
    xf, yf = xs_s / SCALE, ys_s / SCALE

    # fixed arena rectangle in full-resolution pixels
    Lf, Rf, Tf, Bf = L / SCALE, R / SCALE, T / SCALE, min(1080, B / SCALE)
    ax = (xf - Lf) / (Rf - Lf)
    ay = 1.0 - (yf - Tf) / (Bf - Tf)

    dt = 1.0 / fps
    speed = np.hypot(np.gradient(ax, dt), np.gradient(ay, dt)) * ARENA_CM
    step = np.hypot(np.diff(ax, prepend=ax[0]), np.diff(ay, prepend=ay[0])) * ARENA_CM

    df = pd.DataFrame({
        "frame": idx, "time_s": np.round(idx / fps, 3),
        "x_px": np.round(xf, 2), "y_px": np.round(yf, 2),
        "x_arena": np.round(ax, 5), "y_arena": np.round(ay, 5),
        "speed_cm_s": np.round(speed, 3), "step_cm": np.round(step, 3),
        "blob_area": areas, "contrast": 0.0,
        "detected": valid_s, "hand_occlusion": False,
    })
    df.to_csv(os.path.join(outdir, "track.csv"), index=False, encoding="utf-8")
    save_json(os.path.join(outdir, "meta.json"), {
        "video": os.path.basename(video), "frames": int(n), "fps": fps,
        "duration_s": round(n / fps, 2),
        "arena_corners_px": [[Lf, Tf], [Rf, Tf], [Rf, Bf], [Lf, Bf]],
        "arena_size_px": 600, "arena_cm_assumed": ARENA_CM,
        "detected_fraction": round(float(valid_s.mean()), 4),
        "median_blob_area_halfres": int(np.median(areas[valid_s])),
        "total_distance_cm": round(float(step.sum()), 2),
        "mean_speed_cm_s": round(float(speed.mean()), 3),
    })
    print({"frames": int(n), "detected": round(float(valid_s.mean()), 4),
           "median_area": int(np.median(areas[valid_s])),
           "distance_cm": round(float(step.sum()), 1),
           "mean_speed": round(float(speed.mean()), 2)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=VIDEO)
    ap.add_argument("--out", default=os.path.join(OUT, "PHONE"))
    a = ap.parse_args()
    track(a.video, a.out)
