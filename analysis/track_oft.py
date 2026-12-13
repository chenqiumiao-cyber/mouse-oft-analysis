# -*- coding: utf-8 -*-
"""Track a single dark mouse in an open-field video (background subtraction).

Detection runs on half-resolution frames; the body centre is the geometric
centroid of the tail-stripped foreground blob, which is much more stable than an
intensity-weighted centroid (the head is the darkest part and would dominate).

Writes per-frame `track.csv` (pixels + arena-normalised units) and `meta.json`.
"""
import argparse
import os

import cv2
import numpy as np
import pandas as pd

from common import (ANALYSIS, ARENA_CM, OUT, VIDEO_DIR, arena_polygon, homography,
                    imwrite_u, save_json, smooth_track)

SCALE = 0.5
THR = 30
MIN_AREA = 70        # at half resolution (~280 px^2 full res)
MAX_AREA = 3000
HAND_AREA = 2200
MAX_STEP = 40        # px/frame at half res (~8 cm/frame, 2x the fastest mouse sprint)


def build_background(cap, n, step=20, pct=70):
    samples = []
    for i in range(0, n, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, fr = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        samples.append(cv2.resize(g, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA))
    stack = np.stack(samples)
    h, w = stack.shape[1:]
    bg = np.empty((h, w), np.uint8)
    for r0 in range(0, h, 64):
        r1 = min(h, r0 + 64)
        bg[r0:r1] = np.percentile(stack[:, r0:r1, :], pct, axis=0).astype(np.uint8)
    return bg


def detect(gray, bg, mask, pred):
    diff = bg.astype(np.int16) - gray.astype(np.int16)
    fg = ((diff > THR) & mask).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    nlab, lab, stats, cents = cv2.connectedComponentsWithStats(fg, 8)
    best = None
    hand = False
    for i in range(1, nlab):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area > HAND_AREA:
            hand = True
            continue
        if area < MIN_AREA:
            continue
        cx, cy = cents[i]
        dist = 0.0 if pred is None else float(np.hypot(cx - pred[0], cy - pred[1]))
        if pred is not None and dist > MAX_STEP:
            continue
        score = dist + max(0, 200 - area) * 0.5
        if best is None or score < best[0]:
            best = (score, i, dist)
    if best is None:
        return None, hand
    _, i, dist = best
    comp = (lab == i).astype(np.uint8)
    # strip tail / thin appendages before computing the body centre
    core = cv2.morphologyEx(comp, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    if core.sum() < 40:
        core = comp
    ys, xs = np.nonzero(core)
    cx, cy = float(xs.mean()), float(ys.mean())
    area = int(comp.sum())
    contrast = float(diff[comp.astype(bool)].mean())
    return (cx, cy, area, contrast, dist), hand


def track(video, outdir, write_qc_video=False):
    os.makedirs(outdir, exist_ok=True)
    cap = cv2.VideoCapture(video)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    bg = build_background(cap, n)
    corners = arena_polygon(cv2.resize(bg, None, fx=1 / SCALE, fy=1 / SCALE,
                                      interpolation=cv2.INTER_NEAREST))
    H, size = homography(corners)
    hw, hh = bg.shape[1], bg.shape[0]
    mask = np.zeros((hh, hw), np.uint8)
    cv2.fillPoly(mask, [np.round(corners * SCALE).astype(np.int32)], 1)
    mask = cv2.erode(mask, np.ones((5, 5), np.uint8))

    xs = np.full(n, np.nan)
    ys = np.full(n, np.nan)
    areas = np.zeros(n, np.int32)
    contrasts = np.zeros(n)
    valid = np.zeros(n, bool)
    hands = np.zeros(n, bool)
    dists = np.zeros(n)

    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    pred = None
    hist = []
    misses = 0
    for k in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, (hw, hh), interpolation=cv2.INTER_AREA)
        res, hand = detect(g, bg, mask, pred)
        hands[k] = hand
        if res is not None:
            cx, cy, area, contrast, dist = res
            xs[k], ys[k], areas[k], contrasts[k], dists[k] = cx, cy, area, contrast, dist
            valid[k] = True
            misses = 0
            hist.append((cx, cy))
            hist = hist[-8:]
            if len(hist) >= 4:
                vx = hist[-1][0] - hist[-4][0]
                vy = hist[-1][1] - hist[-4][1]
                pred = (hist[-1][0] + 0.5 * vx, hist[-1][1] + 0.5 * vy)
            else:
                pred = (cx, cy)
        else:
            misses += 1
            # hold the last position instead of extrapolating away, and allow
            # global re-acquisition after a short occlusion
            if misses > 20 or not hist:
                pred = None
            else:
                pred = hist[-1]
    cap.release()

    idx = np.arange(n)
    good = np.where(valid)[0]
    if len(good) < 50:
        raise RuntimeError(f"too few detections ({len(good)})")
    for arr in (xs, ys):
        arr[~valid] = np.interp(idx[~valid], good, arr[good])
    xs_s, ys_s, valid_s = smooth_track(xs, ys, valid, fps)
    xs_f, ys_f = xs_s / SCALE, ys_s / SCALE

    pts = np.stack([xs_f, ys_f], axis=1).astype(np.float32).reshape(-1, 1, 2)
    warped = cv2.perspectiveTransform(pts, H).reshape(-1, 2) / size
    # x: left->right, y: bottom->top (so it matches the camera view when plotted)
    ax, ay = warped[:, 0], 1.0 - warped[:, 1]

    t = idx / fps
    dt = 1.0 / fps
    vx = np.gradient(ax, dt)
    vy = np.gradient(ay, dt)
    speed_norm = np.hypot(vx, vy)
    speed_cm = speed_norm * ARENA_CM
    step = np.hypot(np.diff(ax, prepend=ax[0]), np.diff(ay, prepend=ay[0])) * ARENA_CM

    df = pd.DataFrame({
        "frame": idx,
        "time_s": np.round(t, 3),
        "x_px": np.round(xs_f, 2),
        "y_px": np.round(ys_f, 2),
        "x_arena": np.round(ax, 5),
        "y_arena": np.round(ay, 5),
        "speed_cm_s": np.round(speed_cm, 3),
        "step_cm": np.round(step, 3),
        "blob_area": areas,
        "contrast": np.round(contrasts, 1),
        "detected": valid_s,
        "hand_occlusion": hands,
    })
    df.to_csv(os.path.join(outdir, "track.csv"), index=False, encoding="utf-8")

    meta = {
        "video": os.path.basename(video),
        "frames": int(n),
        "fps": fps,
        "duration_s": round(n / fps, 2),
        "arena_corners_px": corners.tolist(),
        "arena_size_px": size,
        "arena_cm_assumed": ARENA_CM,
        "detected_fraction": round(float(valid_s.mean()), 4),
        "median_blob_area_halfres": int(np.median(areas[valid_s])) if valid_s.any() else None,
        "median_contrast": round(float(np.median(contrasts[valid_s])), 1) if valid_s.any() else None,
        "mean_speed_cm_s": round(float(speed_cm.mean()), 3),
        "max_speed_cm_s": round(float(speed_cm.max()), 2),
        "total_distance_cm": round(float(step.sum()), 2),
    }
    save_json(os.path.join(outdir, "meta.json"), meta)
    imwrite_u(os.path.join(outdir, "background.png"), bg)
    print({k: meta[k] for k in ("video", "detected_fraction", "median_blob_area_halfres",
                                "median_contrast", "total_distance_cm", "mean_speed_cm_s",
                                "max_speed_cm_s")})

    if write_qc_video:
        _qc_video(video, outdir, ax, ay, fps)


def _qc_video(video, outdir, ax, ay, fps, every=3, width=696):
    cap = cv2.VideoCapture(video)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) * width / cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    path = os.path.join(outdir, "qc_track.mp4")
    vw = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps / every, (width, h))
    pts = []
    for k in range(0, n, every):
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, fr = cap.read()
        if not ok:
            break
        fr = cv2.resize(fr, (width, h))
        pts.append((int(ax[k] * width), int(ay[k] * h)))
        for a, b in zip(pts[-300:-1], pts[-299:]):
            cv2.line(fr, a, b, (0, 0, 255), 2)
        cv2.circle(fr, pts[-1], 4, (0, 255, 255), -1)
        vw.write(fr)
    vw.release()
    cap.release()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?", default=os.path.join(VIDEO_DIR, "OFT_11.mp4"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--qc-video", action="store_true")
    a = ap.parse_args()
    stem = os.path.splitext(os.path.basename(a.video))[0]
    track(a.video, a.out or os.path.join(OUT, stem), write_qc_video=a.qc_video)
