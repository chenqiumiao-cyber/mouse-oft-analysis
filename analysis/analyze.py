# -*- coding: utf-8 -*-
"""Metrics + figures for open-field trajectories (one animal per CSV)."""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import cm
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter

from common import ANALYSIS, ARENA_CM, FIG, OUT, save_json

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150
plt.rcParams["savefig.dpi"] = 220

C_MAIN = "#1f3b73"
C_ACC = "#c0392b"


def zone_masks(n=400):
    g = (np.arange(n) + 0.5) / n
    X, Y = np.meshgrid(g, g)
    center = (np.abs(X - 0.5) < 0.25) & (np.abs(Y - 0.5) < 0.25)
    wall = (X < 0.125) | (X > 0.875) | (Y < 0.125) | (Y > 0.875)
    return X, Y, center, wall


def compute_metrics(df, t0, t1, fps):
    d = df[(df.time_s >= t0) & (df.time_s <= t1)].reset_index(drop=True)
    x, y = d.x_arena.values, d.y_arena.values
    t = d.time_s.values
    dt = 1.0 / fps

    step = np.hypot(np.diff(x), np.diff(y)) * ARENA_CM
    total_cm = float(step.sum())
    dur = float(t[-1] - t[0])

    speed = np.hypot(np.gradient(x, dt), np.gradient(y, dt)) * ARENA_CM
    # robust speed: 1 s moving average to suppress centroid jitter
    w = max(1, int(round(fps)))
    speed_s = pd.Series(speed).rolling(w, center=True, min_periods=1).mean().values

    immobile = speed_s < 2.0
    # require >=1 s bouts
    bouts = []
    run = 0
    for v in immobile:
        if v:
            run += 1
        else:
            if run >= fps:
                bouts.append(run)
            run = 0
    if run >= fps:
        bouts.append(run)
    immobile_time = sum(bouts) * dt

    _, _, center, wall = zone_masks()
    def in_zone(mask):
        ii = np.clip((y * mask.shape[0]).astype(int), 0, mask.shape[0] - 1)
        jj = np.clip((x * mask.shape[1]).astype(int), 0, mask.shape[1] - 1)
        return mask[ii, jj]

    center_flag = in_zone(center)
    wall_flag = in_zone(wall)
    entries = int(np.sum(np.diff(center_flag.astype(int)) == 1))
    latency = float(t[np.argmax(center_flag)] - t[0]) if center_flag.any() else None

    bins = np.arange(t0, t1 + 1, 60)
    per_min = []
    for a, b in zip(bins[:-1], bins[1:]):
        m = (t >= a) & (t < b)
        if m.sum() > 1:
            seg = np.hypot(np.diff(x[m]), np.diff(y[m])).sum() * ARENA_CM
            per_min.append({"start_s": float(a), "distance_cm": round(float(seg), 1),
                            "mean_speed_cm_s": round(float(seg / (b - a)), 2),
                            "center_time_pct": round(float(center_flag[m].mean() * 100), 1)})

    return {
        "window_s": [float(t0), float(t1)],
        "duration_s": round(dur, 1),
        "total_distance_cm": round(total_cm, 1),
        "total_distance_m": round(total_cm / 100, 2),
        "mean_speed_cm_s": round(float(speed_s.mean()), 2),
        "median_speed_cm_s": round(float(np.median(speed_s)), 2),
        "max_speed_cm_s": round(float(np.percentile(speed_s, 99.5)), 1),
        "immobile_time_s": round(float(immobile_time), 1),
        "immobile_pct": round(100 * immobile_time / dur, 1),
        "center_time_pct": round(float(center_flag.mean() * 100), 1),
        "wall_time_pct": round(float(wall_flag.mean() * 100), 1),
        "center_entries": entries,
        "latency_to_center_s": None if latency is None else round(latency, 1),
        "distance_per_min": per_min,
        "trajectory_points": int(len(d)),
    }


def _path_collection(x, y, c, cmap, lw=1.3):
    pts = np.array([x, y]).T.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    norm = plt.Normalize(np.nanmin(c), np.nanmax(c))
    lc = LineCollection(segs, cmap=cmap, norm=norm, linewidths=lw, alpha=0.95)
    lc.set_array(c[:-1])
    return lc


def fig_trajectory(df, m, out_path):
    d = df[(df.time_s >= m["window_s"][0]) & (df.time_s <= m["window_s"][1])]
    x, y, t = d.x_arena.values, d.y_arena.values, d.time_s.values
    fig, ax = plt.subplots(figsize=(7.4, 7.4))
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, lw=2.5, ec="black", label="场地边界"))
    ax.add_patch(Rectangle((0.125, 0.125), 0.75, 0.75, fill=False, lw=1.0,
                           ec="#999999", ls=(0, (4, 3)), label="贴壁区 (5 cm)"))
    ax.add_patch(Rectangle((0.25, 0.25), 0.5, 0.5, fill=False, lw=1.2,
                           ec="#2e86de", ls=(0, (1, 2)), label="中央区 (50% 边长)"))

    lc = _path_collection(x, y, t, "turbo", lw=1.0)
    ax.add_collection(lc)
    ax.scatter([x[0]], [y[0]], s=90, c="#2ecc71", edgecolor="k", zorder=5, label="起点")
    ax.scatter([x[-1]], [y[-1]], s=90, c="#e74c3c", edgecolor="k", zorder=5, label="终点")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_aspect("equal")
    ax.set_xlabel("归一化 X（场地宽度）")
    ax.set_ylabel("归一化 Y（场地宽度）")
    ax.set_title(f"小鼠旷场运动轨迹（{m['duration_s']:.0f} s，全长 {m['total_distance_m']:.1f} m）",
                 fontsize=13, pad=12)
    cb = fig.colorbar(lc, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("时间 (s)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=4, framealpha=0.9,
              fontsize=8.5, handlelength=1.8)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def fig_speed_path(df, m, out_path):
    d = df[(df.time_s >= m["window_s"][0]) & (df.time_s <= m["window_s"][1])]
    x, y, s = d.x_arena.values, d.y_arena.values, d.speed_cm_s.values
    fig, ax = plt.subplots(figsize=(7.4, 7.0))
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, lw=2.5, ec="black"))
    ax.add_patch(Rectangle((0.25, 0.25), 0.5, 0.5, fill=False, lw=1.2,
                           ec="#2e86de", ls=(0, (1, 2))))
    lc = _path_collection(x, y, s, "magma", lw=1.2)
    ax.add_collection(lc)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_aspect("equal")
    ax.set_xlabel("归一化 X")
    ax.set_ylabel("归一化 Y")
    ax.set_title("轨迹按瞬时速度着色", fontsize=13, pad=12)
    cb = fig.colorbar(lc, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("速度 (cm/s)")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def fig_heatmap(df, m, out_path, contours=True):
    d = df[(df.time_s >= m["window_s"][0]) & (df.time_s <= m["window_s"][1])]
    x, y = d.x_arena.values, d.y_arena.values
    H, xe, ye = np.histogram2d(x, y, bins=50, range=[[0, 1], [0, 1]])
    H = gaussian_filter(H, 1.6)
    fig, ax = plt.subplots(figsize=(7.4, 7.0))
    im = ax.imshow(H.T, origin="lower", extent=[0, 1, 0, 1], cmap="inferno", aspect="equal")
    if contours:
        levels = np.linspace(0.2 * H.max(), 0.95 * H.max(), 5)
        ax.contour(np.linspace(0, 1, 50), np.linspace(0, 1, 50), H.T, levels=levels,
                   colors="white", linewidths=0.5, alpha=0.55)
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, lw=2.5, ec="black"))
    ax.add_patch(Rectangle((0.25, 0.25), 0.5, 0.5, fill=False, lw=1.2,
                           ec="#2e86de", ls=(0, (1, 2))))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("归一化 X")
    ax.set_ylabel("归一化 Y")
    ax.set_title("停留时间热图（2D 占用密度）", fontsize=13, pad=12)
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("相对停留密度")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def fig_speed_time(df, m, out_path):
    d = df[(df.time_s >= m["window_s"][0]) & (df.time_s <= m["window_s"][1])]
    t, s = d.time_s.values, d.speed_cm_s.values
    fig, ax = plt.subplots(figsize=(9.2, 3.6))
    # 1-s binned median: robust to centroid jitter, keeps the locomotion structure
    bin_s = 1.0
    edges = np.arange(np.floor(t[0]), np.ceil(t[-1]) + bin_s, bin_s)
    which = np.digitize(t, edges) - 1
    med = np.full(len(edges) - 1, np.nan)
    for i in range(len(edges) - 1):
        vals = s[which == i]
        if len(vals):
            med[i] = np.median(vals)
    cen = 0.5 * (edges[:-1] + edges[1:])
    ax.fill_between(cen, 0, med, color="#9bb7d4", alpha=0.55, step="mid", label="速度（1 s 中位数）")
    ax.plot(cen, med, color=C_MAIN, lw=1.1)
    trend = pd.Series(med).rolling(30, min_periods=5, center=True).mean().values
    ax.plot(cen, trend, color=C_ACC, lw=1.6, label="30 s 趋势")
    ax.axhline(2.0, color="#7f8c8d", ls="--", lw=0.9, label="静止阈值 2 cm/s")
    ax.set_xlabel("时间 (s)")
    ax.set_ylabel("速度 (cm/s)")
    ax.set_xlim(t[0], t[-1])
    ax.set_ylim(0, max(12, np.nanpercentile(med, 99) * 1.15))
    ax.set_title("速度时间序列与累计路程", fontsize=12)
    ax.legend(loc="upper left", fontsize=8, ncol=3, framealpha=0.9)
    ax2 = ax.twinx()
    ax2.plot(t, np.cumsum(d.step_cm.values), color="#e67e22", lw=1.4, alpha=0.95)
    ax2.set_ylabel("累计路程 (cm)", color="#e67e22")
    ax2.tick_params(axis="y", colors="#e67e22")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def fig_summary(df, m, out_path):
    d = df[(df.time_s >= m["window_s"][0]) & (df.time_s <= m["window_s"][1])]
    fig = plt.figure(figsize=(10.5, 6.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.05], hspace=0.48, wspace=0.32)

    ax1 = fig.add_subplot(gs[0, 0])
    pm = pd.DataFrame(m["distance_per_min"])
    ax1.bar(pm.start_s / 60 + 0.5, pm.distance_cm / 100, width=0.72, color=C_MAIN, alpha=0.85)
    ax1.set_xlabel("时间 (min)")
    ax1.set_ylabel("路程 (m)")
    ax1.set_title("每分钟运动量", fontsize=10)
    nmin = max(2, int(np.ceil(m["duration_s"] / 60)))
    ax1.set_xticks(range(0, nmin + 1, 1 if nmin <= 6 else 2))

    ax2 = fig.add_subplot(gs[0, 1])
    ax2.hist(d.speed_cm_s, bins=60, range=(0, 40), color="#5b8db8", alpha=0.9)
    ax2.axvline(2.0, color=C_ACC, ls="--", lw=1)
    ax2.set_xlabel("速度 (cm/s)")
    ax2.set_ylabel("帧数")
    ax2.set_title("速度分布", fontsize=10)

    ax3 = fig.add_subplot(gs[0, 2])
    parts = [m["center_time_pct"], 100 - m["center_time_pct"]]
    ax3.pie(parts, labels=["中央区", "外周区"], autopct="%.1f%%",
            colors=["#2e86de", "#bdc3c7"], startangle=90,
            textprops={"fontsize": 9}, wedgeprops={"width": 0.42, "edgecolor": "w"})
    ax3.set_title("区域停留比例", fontsize=10)

    ax4 = fig.add_subplot(gs[1, :])
    ax4.axis("off")
    ax4.set_title("行为学汇总指标", fontsize=11, loc="left")
    labels = [
        ("总路程", f"{m['total_distance_m']:.2f} m"),
        ("平均速度", f"{m['mean_speed_cm_s']:.1f} cm/s"),
        ("静止时间占比", f"{m['immobile_pct']:.1f} %"),
        ("中央区停留", f"{m['center_time_pct']:.1f} %"),
        ("中央区进入", f"{m['center_entries']} 次"),
        ("首次进入潜伏期", "—" if m["latency_to_center_s"] is None else f"{m['latency_to_center_s']} s"),
        ("最大速度 (99.5%)", f"{m['max_speed_cm_s']:.1f} cm/s"),
        ("贴壁时间", f"{m['wall_time_pct']:.1f} %"),
    ]
    for i, (k, v) in enumerate(labels):
        row, col = divmod(i, 4)
        xx = 0.02 + col * 0.25
        yy = 0.86 - row * 0.42
        ax4.text(xx, yy, k, fontsize=9.5, color="#666666", transform=ax4.transAxes)
        ax4.text(xx, yy - 0.14, v, fontsize=13.5, color="#1a2a3a", weight="bold",
                 transform=ax4.transAxes)
    fig.suptitle(f"{m.get('label', '')} 旷场行为轨迹分析", fontsize=14, y=0.99)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def fig_segments(df, m, out_path, seg_s=120):
    d = df[(df.time_s >= m["window_s"][0]) & (df.time_s <= m["window_s"][1])]
    t0, t1 = m["window_s"]
    nseg = int(np.ceil((t1 - t0) / seg_s))
    cols = 3
    rows = int(np.ceil(nseg / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(3.4 * cols, 3.4 * rows))
    axes = np.atleast_2d(axes)
    for k in range(nseg):
        ax = axes[k // cols, k % cols]
        a, b = t0 + k * seg_s, min(t1, t0 + (k + 1) * seg_s)
        s = d[(d.time_s >= a) & (d.time_s <= b)]
        ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, lw=1.2, ec="black"))
        ax.add_patch(Rectangle((0.25, 0.25), 0.5, 0.5, fill=False, lw=0.7,
                               ec="#2e86de", ls=(0, (1, 2))))
        if len(s):
            ax.plot(s.x_arena, s.y_arena, lw=0.7, color=cm.viridis(k / max(1, nseg - 1)))
            ax.scatter(s.x_arena.iloc[0], s.y_arena.iloc[0], s=14, color="#2ecc71", zorder=4)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")
        ax.set_title(f"{a/60:.0f}–{b/60:.0f} min", fontsize=8)
    for k in range(nseg, rows * cols):
        axes[k // cols, k % cols].axis("off")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def analyze(csv_path, outdir, label, t0=None, t1=None, fps=25.0, contours=True):
    os.makedirs(outdir, exist_ok=True)
    df = pd.read_csv(csv_path)
    t0 = float(df.time_s.iloc[0]) if t0 is None else t0
    t1 = float(df.time_s.iloc[-1]) if t1 is None else t1
    m = compute_metrics(df, t0, t1, fps)
    m["label"] = label
    m["fps"] = fps
    save_json(os.path.join(outdir, "metrics.json"), m)

    fig_trajectory(df, m, os.path.join(outdir, "fig1_trajectory.png"))
    fig_speed_path(df, m, os.path.join(outdir, "fig2_speed_path.png"))
    fig_heatmap(df, m, os.path.join(outdir, "fig3_heatmap.png"), contours)
    fig_speed_time(df, m, os.path.join(outdir, "fig4_speed_time.png"))
    fig_summary(df, m, os.path.join(outdir, "fig5_summary.png"))
    fig_segments(df, m, os.path.join(outdir, "fig6_segments.png"))
    print(json.dumps({k: v for k, v in m.items() if k != "distance_per_min"},
                     ensure_ascii=False, indent=1))
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="OFT")
    ap.add_argument("--t0", type=float, default=None)
    ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--no-contour", action="store_true")
    a = ap.parse_args()
    analyze(a.csv, a.out, a.label, a.t0, a.t1, a.fps, contours=not a.no_contour)


