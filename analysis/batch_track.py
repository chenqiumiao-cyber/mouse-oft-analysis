# -*- coding: utf-8 -*-
"""Batch: track every OFT video in 旷场视频/ and export per-frame CSV."""
import glob
import os
import sys
import time

from common import OUT, VIDEO_DIR
from track_oft import track

videos = sorted(glob.glob(os.path.join(VIDEO_DIR, "OFT_*.mp4")))
print("videos:", [os.path.basename(v) for v in videos])
for v in videos:
    stem = os.path.splitext(os.path.basename(v))[0]
    t0 = time.time()
    try:
        track(v, os.path.join(OUT, stem))
        print(f"{stem}: {time.time()-t0:.1f}s", flush=True)
    except Exception as e:
        print(f"{stem}: FAILED {e}", flush=True)
