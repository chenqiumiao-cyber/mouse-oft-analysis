# -*- coding: utf-8 -*-
"""Probe the phone video: floor quad + dark-mouse detection on sample frames."""
import os

import cv2
import numpy as np

from common import imwrite_u

VIDEO = r"C:\Users\qiumin\Pictures\Camera Roll\WIN_20261115_11_00_11_Pro.mp4"
OUT = r"C:\Users\qiumin\Desktop\新建文件夹\analysis\probe2"


def floor_quad(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (0, 0, 165), (180, 70, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None, m
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.15 * bgr.shape[0] * bgr.shape[1]:
        return None, m
    hull = cv2.convexHull(c)
    ap = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
    if len(ap) != 4:
        ap = cv2.boxPoints(cv2.minAreaRect(c)).astype(np.int32).reshape(-1, 1, 2)
    return ap.reshape(-1, 2).astype(np.float32), m


def mouse_mask(bgr, quad):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    dark = cv2.inRange(hsv, (0, 0, 0), (180, 255, 75))
    roi = np.zeros(bgr.shape[:2], np.uint8)
    cv2.fillPoly(roi, [quad.astype(np.int32)], 255)
    roi = cv2.dilate(roi, np.ones((45, 45), np.uint8))
    m = cv2.bitwise_and(dark, roi)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    return m


cap = cv2.VideoCapture(VIDEO)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
for k in (0, 800, 1600, 2400, 3200, 3902):
    cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, fr = cap.read()
    if not ok:
        print(k, "read fail")
        continue
    small = cv2.resize(fr, None, fx=0.5, fy=0.5)
    q, fm = floor_quad(small)
    print(k, "quad", None if q is None else q.astype(int).tolist())
    if q is None:
        continue
    mm = mouse_mask(small, q)
    nlab, lab, stats, cents = cv2.connectedComponentsWithStats(mm, 8)
    comps = sorted([(int(stats[i, cv2.CC_STAT_AREA]), tuple(np.round(cents[i]).astype(int)))
                    for i in range(1, nlab)], reverse=True)[:3]
    print("   comps", comps)
    vis = small.copy()
    cv2.polylines(vis, [q.astype(np.int32)], True, (0, 255, 0), 2)
    if comps:
        cv2.circle(vis, comps[0][1], 18, (0, 0, 255), 2)
    imwrite_u(os.path.join(OUT, f"det_{k:04d}.png"), vis)
cap.release()
