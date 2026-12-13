# -*- coding: utf-8 -*-
"""Draw the tracked mouse (bounding box + centre + recent trail + HUD) on the
original video and export an annotated MP4 at the source resolution.

Modes:
  phone  brightness segmentation (white floor / black mouse)
  oft    background subtraction (median background from the tracking pass)
"""
import argparse
import os
from collections import deque

import cv2
import numpy as np
import pandas as pd

from common import OUT, VIDEO_DIR, imread_u

PHONE_VIDEO = r"C:\Users\qiumin\Pictures\Camera Roll\WIN_20261115_11_00_11_Pro.mp4"
# arena rectangle (half-res) for the phone arena
L, R, T, B = 180, 710, 12, 540


def mouse_box_phone(small, cx, cy):
    v = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[:, :, 2]
    m = (v < 85).astype(np.uint8)
    m[: max(0, T - 15), :] = 0
    m[B:, :] = 0
    m[:, : max(0, L - 15)] = 0
    m[:, R + 15:] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    nlab, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
    best = None
    for i in range(1, nlab):
        area = stats[i, cv2.CC_STAT_AREA]
        if area < 150:
            continue
        d = float(np.hypot(cents[i][0] - cx, cents[i][1] - cy))
        if best is None or d < best[0]:
            best = (d, i)
    if best is None or best[0] > 60:
        return None
    i = best[1]
    x, y, w, h = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP], \
        stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
    return x, y, w, h


def mouse_box_oft(gray, bg, cx, cy):
    diff = bg.astype(np.int16) - gray.astype(np.int16)
    m = (diff > 32).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((4, 4), np.uint8))
    nlab, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
    best = None
    for i in range(1, nlab):
        if stats[i, cv2.CC_STAT_AREA] < 40:
            continue
        d = float(np.hypot(cents[i][0] - cx, cents[i][1] - cy))
        if best is None or d < best[0]:
            best = (d, i)
    if best is None or best[0] > 30:
        return None
    i = best[1]
    return (stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP],
            stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT])


def annotate(video, track_csv, out_path, mode, fps_override=None, max_frames=None,
             box_scale=1.35, trail_s=4.0):
    df = pd.read_csv(track_csv)
    cap = cv2.VideoCapture(video)
    fps = fps_override or cap.get(cv2.CAP_PROP_FPS)
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if max_frames:
        n = min(n, max_frames)
    bg = None
    if mode == "oft":
        bg = np.load(os.path.join(os.path.dirname(track_csv), "bg.npy"))
        target = (int(W * 0.5), int(H * 0.5))
        if bg.shape[::-1] != target:
            bg = cv2.resize(bg, target, interpolation=cv2.INTER_AREA)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    vw = cv2.VideoWriter(out_path, fourcc, fps, (W, H))
    if not vw.isOpened():
        raise RuntimeError("VideoWriter failed")

    scale = 0.5
    xsf = W / 1920.0 if mode == "phone" else 1.0
    trail = deque(maxlen=int(trail_s * fps))
    for k in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        row = df.iloc[min(k, len(df) - 1)]
        cx, cy = float(row.x_px) * xsf, float(row.y_px) * xsf
        small = cv2.resize(fr, (int(W * scale), int(H * scale)), interpolation=cv2.INTER_AREA)
        if mode == "phone":
            box = mouse_box_phone(small, cx * scale, cy * scale)
        else:
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            box = mouse_box_oft(gray, bg, cx * scale, cy * scale)
        if box is not None:
            x, y, w, h = [v / scale for v in box]
            # enlarge the tight mask box a little so it frames the whole animal
            cx0, cy0 = x + w / 2, y + h / 2
            w, h = w * box_scale, h * box_scale
            x, y = cx0 - w / 2, cy0 - h / 2
            p1 = (int(max(0, x)), int(max(0, y)))
            p2 = (int(min(W - 1, x + w)), int(min(H - 1, y + h)))
            cv2.rectangle(fr, p1, p2, (60, 255, 60), max(2, W // 480))
        trail.append((int(cx), int(cy)))
        pts = list(trail)
        for a, b in zip(pts[:-1], pts[1:]):
            cv2.line(fr, a, b, (0, 215, 255), max(2, W // 640), cv2.LINE_AA)
        cv2.circle(fr, (int(cx), int(cy)), max(4, W // 300), (0, 255, 255), -1, cv2.LINE_AA)

        # HUD (top-left, on the wooden surround rather than over the arena)
        pad = max(10, W // 120)
        font = max(0.6, W / 1900)
        thick = max(2, W // 800)
        line_h = int(40 * font)
        lines = [f"t = {k / fps:6.1f} s",
                 f"v = {row.speed_cm_s:4.1f} cm/s",
                 f"d = {df.step_cm.iloc[:k + 1].sum() / 100:5.2f} m"]
        box_h = line_h * len(lines) + int(18 * font)
        box_w = int(300 * font)
        overlay = fr.copy()
        cv2.rectangle(overlay, (pad, pad), (pad + box_w, pad + box_h), (25, 25, 25), -1)
        fr = cv2.addWeighted(overlay, 0.55, fr, 0.45, 0)
        for i, s in enumerate(lines):
            cv2.putText(fr, s, (pad + 14, pad + int(20 * font) + line_h * (i + 1)),
                        cv2.FONT_HERSHEY_SIMPLEX, font * 1.05, (255, 255, 255), thick, cv2.LINE_AA)
        vw.write(fr)
    vw.release()
    cap.release()
    print("wrote", out_path, os.path.getsize(out_path) / 1e6, "MB")


def to_h264(src, dst, crf=23):
    import subprocess
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    r = subprocess.run([ff, "-y", "-i", src, "-c:v", "libx264", "-crf", str(crf),
                        "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", dst],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError((r.stderr or "")[-800:])
    os.remove(src)
    print("h264:", dst, round(os.path.getsize(dst) / 1e6, 1), "MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["phone", "oft"], default="phone")
    ap.add_argument("--video", default=None)
    ap.add_argument("--track", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.mode == "phone":
        video = a.video or PHONE_VIDEO
        track = a.track or os.path.join(OUT, "PHONE", "track.csv")
        out = a.out or os.path.join(OUT, "PHONE", "annotated.mp4")
    else:
        video = a.video or os.path.join(VIDEO_DIR, "OFT_11.mp4")
        track = a.track or os.path.join(OUT, "OFT_11", "track.csv")
        out = a.out or os.path.join(OUT, "OFT_11", "annotated.mp4")
    raw = out.replace(".mp4", "_raw.mp4")
    annotate(video, track, raw, a.mode, fps_override=None, max_frames=None)
    to_h264(raw, out)
