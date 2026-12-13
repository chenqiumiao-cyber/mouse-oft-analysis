# -*- coding: utf-8 -*-
"""Shared helpers (unicode-safe image IO, arena geometry, smoothing)."""
import json
import os

import cv2
import numpy as np

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO_DIR = os.path.join(WS, "旷场视频")
ANALYSIS = os.path.join(WS, "analysis")
OUT = os.path.join(ANALYSIS, "output")
FIG = os.path.join(ANALYSIS, "figures")

# Arena side length in cm (assumption; standard open-field box). Change if known.
ARENA_CM = 40.0


def imread_u(path, flags=cv2.IMREAD_COLOR):
    with open(path, "rb") as f:
        data = np.frombuffer(f.read(), np.uint8)
    return cv2.imdecode(data, flags)


def imwrite_u(path, img):
    ext = os.path.splitext(path)[1] or ".png"
    ok, buf = cv2.imencode(ext, img)
    if not ok:
        raise RuntimeError(f"encode failed: {path}")
    with open(path, "wb") as f:
        f.write(buf.tobytes())


def arena_polygon(bg_gray):
    """Return 4x2 float32 corners (TL, TR, BR, BL) of the bright arena floor."""
    blur = cv2.GaussianBlur(bg_gray, (31, 31), 0)
    m = cv2.inRange(blur, 88, 128)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cands = [c for c in cnts if 80000 < cv2.contourArea(c) < 400000]
    if not cands:
        raise RuntimeError("arena not found")
    c = max(cands, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    peri = cv2.arcLength(hull, True)
    ap = cv2.approxPolyDP(hull, 0.02 * peri, True)
    if len(ap) != 4:
        rect = cv2.minAreaRect(c)
        ap = cv2.boxPoints(rect).astype(np.int32).reshape(-1, 1, 2)
    pts = ap.reshape(-1, 2).astype(np.float32)
    # order: TL, TR, BR, BL
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    ordered = np.array([
        pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]
    ], dtype=np.float32)
    return ordered


def homography(corners, size=600):
    dst = np.array([[0, 0], [size, 0], [size, size], [0, size]], np.float32)
    return cv2.getPerspectiveTransform(corners, dst), size


def smooth_track(x, y, valid, fps):
    """Median filter then Savitzky-Golay smoothing, with gap interpolation."""
    from scipy.signal import medfilt, savgol_filter

    x = x.astype(np.float64).copy()
    y = y.astype(np.float64).copy()
    v = valid.astype(bool).copy()
    if v.sum() < 5:
        return x, y, v
    idx = np.arange(len(x))
    # fill gaps by interpolation (up to 2 s)
    good = np.where(v)[0]
    for arr in (x, y):
        arr[~v] = np.interp(idx[~v], good, arr[good])
    k = max(3, int(round(fps * 0.2)) | 1)
    x = medfilt(x, k)
    y = medfilt(y, k)
    win = max(5, int(round(fps * 0.4)) | 1)
    x = savgol_filter(x, win, 2)
    y = savgol_filter(y, win, 2)
    return x, y, v


def save_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
