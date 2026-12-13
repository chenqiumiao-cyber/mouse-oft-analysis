# -*- coding: utf-8 -*-
"""DeepLabCut 参考流程：SuperAnimal-TopViewMouse 零样本关键点推理 → 轨迹 CSV。

本脚本需要单独安装 DeepLabCut 3.x（PyTorch 后端）与预训练权重，未包含在当前
轻量分析环境中。装好后可直接生成与 `track_oft.py` 相同格式的 CSV，后续
`analyze.py` / 报告流水线无需修改。

安装（建议单独 conda 环境）::

    conda create -n dlc python=3.11 -y && conda activate dlc
    pip install "deeplabcut[gui]" -i https://mirrors.aliyun.com/pypi/simple/
    # 国内访问 HuggingFace 受限时使用镜像
    set HF_ENDPOINT=https://hf-mirror.com

运行::

    python dlc_superanimal_track.py "..\\旷场视频\\OFT_11.mp4" --out output\\OFT_11_dlc

首次运行会自动下载 superanimal_topviewmouse 的 detector + pose 权重
（约 200-400 MB）。若已有自己训练的 DLC 项目，用 `--project-config` 指向
config.yaml，脚本会调用 analyze_videos 而不是 SuperAnimal。
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ARENA_CM, OUT, VIDEO_DIR, save_json  # noqa: E402

# SuperAnimal-TopViewMouse 的 27 个关键点中，用于计算身体中心的点
CENTER_PARTS = ["body_center", "bodycentre", "center", "neck", "head_center", "head"]
NOSE_PARTS = ["nose"]


def run_superanimal(video, dest, model="hrnet_w32",
                    detector="fasterrcnn_resnet50_fpn_v2", device="auto"):
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
    import deeplabcut

    deeplabcut.video_inference_superanimal(
        videos=[str(video)],
        superanimal_name="superanimal_topviewmouse",
        model_name=model,
        detector_name=detector,
        dest_folder=str(dest),
        batch_size=1,
        detector_batch_size=1,
        create_labeled_video=True,
        plot_trajectories=False,
        device=device,
    )


def run_project(video, dest, config):
    import deeplabcut
    deeplabcut.analyze_videos(config, [str(video)], destfolder=str(dest),
                              save_as_csv=True)


def load_predictions(dest, stem):
    """Read DLC 3 output: prefer the H5 table, fall back to the JSON predictions."""
    h5s = sorted(glob.glob(os.path.join(dest, f"*{stem}*.h5")))
    if h5s:
        df = pd.read_hdf(h5s[-1])
        return _from_h5(df)
    js = sorted(glob.glob(os.path.join(dest, f"*{stem}*.json")))
    if js:
        with open(js[-1], encoding="utf-8") as f:
            return _from_json(json.load(f))
    raise FileNotFoundError(f"no DLC output for {stem} in {dest}")


def _from_h5(df):
    if isinstance(df.columns, pd.MultiIndex):
        parts = sorted({c[1] for c in df.columns})
        scorer = df.columns[0][0]
    else:
        raise ValueError("unexpected H5 layout")
    out = {}
    for p in parts:
        out[p] = np.column_stack([df[(scorer, p, "x")].values,
                                  df[(scorer, p, "y")].values])
    return out


def _from_json(payload):
    """dlc3 video-inference JSON: {'predictions': [{... 'bodyparts': [[x,y,c],...]}]}."""
    bodyparts = payload.get("metadata", {}).get("bodyparts")
    frames = payload["predictions"]
    n = len(frames)
    out = {p: np.full((n, 2), np.nan) for p in bodyparts}
    for i, fr in enumerate(frames):
        arr = np.asarray(fr.get("bodyparts", []), dtype=float)
        if arr.ndim == 3:      # (individuals, bodyparts, 3)
            arr = arr[0]
        for j, p in enumerate(bodyparts):
            if j < len(arr) and arr[j, 2] >= 0.1:
                out[p][i] = arr[j, :2]
    return out


def pick_center(kps, prefer=None):
    names = list(kps)
    if prefer:
        cand = [p for p in prefer if p in kps]
    else:
        cand = [p for p in CENTER_PARTS if p in kps]
    if cand:
        return np.nanmean(np.stack([kps[p] for p in cand]), axis=0), cand
    arr = np.stack([kps[p] for p in names])
    return np.nanmean(arr, axis=0), names


def to_arena(xy, corners):
    import cv2
    dst = np.array([[0, 0], [600, 0], [600, 600], [0, 600]], np.float32)
    H = cv2.getPerspectiveTransform(np.asarray(corners, np.float32), dst)
    pts = xy.astype(np.float32).reshape(-1, 1, 2)
    w = cv2.perspectiveTransform(pts, H).reshape(-1, 2) / 600.0
    return w[:, 0], 1.0 - w[:, 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?", default=os.path.join(VIDEO_DIR, "OFT_11.mp4"))
    ap.add_argument("--out", default=None, help="output folder (default output/<stem>_dlc)")
    ap.add_argument("--infer", action="store_true", help="run DLC inference first")
    ap.add_argument("--project-config", default=None, help="path to a trained DLC config.yaml")
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--center-parts", nargs="*", default=None)
    a = ap.parse_args()

    stem = os.path.splitext(os.path.basename(a.video))[0]
    dest = a.out or os.path.join(OUT, f"{stem}_dlc")
    os.makedirs(dest, exist_ok=True)

    if a.project_config:
        run_project(a.video, dest, a.project_config)
    elif a.infer:
        run_superanimal(a.video, dest)

    kps = load_predictions(dest, stem)
    xy, used = pick_center(kps, a.center_parts)
    n = len(xy)

    # arena corners from the validated tracking run (pixel coordinates)
    meta_path = os.path.join(OUT, stem, "meta.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            corners = json.load(f)["arena_corners_px"]
    else:
        raise RuntimeError("run track_oft.py first (arena corners missing)")

    ax, ay = to_arena(xy, corners)
    valid = np.isfinite(ax) & np.isfinite(ay)
    df = pd.DataFrame({
        "frame": np.arange(n),
        "time_s": np.round(np.arange(n) / a.fps, 3),
        "x_px": np.round(xy[:, 0], 2),
        "y_px": np.round(xy[:, 1], 2),
        "x_arena": np.round(ax, 5),
        "y_arena": np.round(ay, 5),
        "detected": valid,
        "hand_occlusion": False,
    })
    df.to_csv(os.path.join(dest, "track.csv"), index=False, encoding="utf-8")
    save_json(os.path.join(dest, "meta.json"), {
        "video": os.path.basename(a.video), "frames": int(n), "fps": a.fps,
        "center_parts": list(used), "arena_cm_assumed": ARENA_CM,
        "detected_fraction": round(float(valid.mean()), 4), "engine": "deeplabcut",
    })
    print(f"wrote {os.path.join(dest, 'track.csv')} using {used}")


if __name__ == "__main__":
    main()
