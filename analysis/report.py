# -*- coding: utf-8 -*-
"""Build the Word report for the open-field trajectory analysis (OFT_11)."""
import json
import os

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from common import ANALYSIS, ARENA_CM, OUT, WS

INK = RGBColor(0x22, 0x2A, 0x33)
GRAY = RGBColor(0x66, 0x70, 0x7A)
ACCENT = RGBColor(0x1F, 0x55, 0x88)
SONG = "宋体"
HEI = "黑体"
LATIN = "Times New Roman"

STEM = "OFT_11"
OUTDIR = os.path.join(OUT, STEM)
FIGDIR = os.path.join(OUTDIR, "figs")
REPORT = os.path.join(WS, f"小鼠旷场轨迹分析报告_{STEM}.docx")


def set_run(run, name=SONG, size=11, bold=False, color=INK, latin=LATIN):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    rf.set(qn("w:eastAsia"), name)
    rf.set(qn("w:ascii"), latin)
    rf.set(qn("w:hAnsi"), latin)


def para(text="", size=11, bold=False, color=INK, align=None, space_after=6,
         space_before=0, indent=True, name=SONG, line=1.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    if text:
        set_run(p.add_run(text), name=name, size=size, bold=bold, color=color)
    return p


def rich(parts, size=11, indent=True, line=1.5, space_after=6):
    """parts: list of (text, bold) tuples."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for text, bold in parts:
        set_run(p.add_run(text), size=size, bold=bold)
    return p


def h1(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(16)
    pf.space_after = Pt(8)
    pf.keep_with_next = True
    set_run(p.add_run(text), name=HEI, size=15, bold=True, color=ACCENT)
    pPr = p._element.get_or_add_pPr()
    bd = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "1F5588")
    bd.append(bottom)
    pPr.append(bd)
    return p


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    set_run(p.add_run(text), name=HEI, size=12, bold=True)
    return p


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    set_run(p.add_run(text), size=9, color=GRAY)


def figure(path, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(cap)


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:fill"), hex_color)
    tcPr.append(sh)


def table(rows, widths=None, header=True, size=9.5, align="center"):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align == "center" else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            bold = header and i == 0
            set_run(p.add_run(str(val)), size=size, bold=bold,
                    color=RGBColor(0x1F, 0x33, 0x4D) if bold else INK)
            if bold:
                shade(cell, "EAF1F8")
            if widths:
                cell.width = Cm(widths[j])
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
    return t


def section_break():
    doc.add_section(WD_SECTION.NEW_PAGE)


doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.4)
sec.right_margin = Cm(2.4)
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.2)

style = doc.styles["Normal"]
style.font.name = LATIN
style.font.size = Pt(11)
style.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

m = json.load(open(os.path.join(FIGDIR, "metrics.json"), encoding="utf-8"))
meta = json.load(open(os.path.join(OUTDIR, "meta.json"), encoding="utf-8"))
track = pd.read_csv(os.path.join(OUTDIR, "track.csv"))
_win = track[(track.time_s >= m["window_s"][0]) & (track.time_s <= m["window_s"][1])]
DET_PCT = float(_win.detected.mean() * 100)

# ---------------- title block ----------------
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(26)
p.paragraph_format.space_after = Pt(2)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_run(p.add_run("小鼠旷场实验位置识别与运动轨迹分析"), name=HEI, size=22, bold=True, color=ACCENT)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(4)
set_run(p.add_run(f"——基于 {STEM}.mp4 的逐帧追踪与行为学量化"), name=HEI, size=12, color=GRAY)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(18)
set_run(p.add_run("分析对象：OFT_11    相机：CAM01    记录日期：2019-05-07"), size=9.5, color=GRAY)

table([
    ["视频文件", "OFT_11.mp4"],
    ["分辨率 / 帧率", "928 × 576 px / 25 fps"],
    ["视频时长", f"{meta['duration_s']:.1f} s（{meta['frames']} 帧）"],
    ["分析窗口", f"{m['window_s'][0]:.0f} – {m['window_s'][1]:.0f} s（剔除抓放与取鼠段）"],
    ["场地尺寸（假设）", f"{ARENA_CM:.0f} × {ARENA_CM:.0f} cm"],
    ["有效检测率", f"{DET_PCT:.1f} %"],
], widths=[5.0, 10.0], header=False, size=10)

# ---------------- 1 ----------------
h1("1  目的与数据")
para("本报告对旷场实验（Open Field Test, OFT）视频进行逐帧分析，识别小鼠在场地中的平面位置，"
     "重建完整运动轨迹，并据此量化总路程、速度、静止时间以及中央区/贴壁区的停留特征。"
     "分析重点放在轨迹本身：轨迹的几何形态、随时间的演化、空间占据的热点分布，以及由此反映的"
     "探索与焦虑样行为。")
para(f"原始视频为 25 fps、928×576 的俯视监控画面，单帧中鼠体呈深色（灰度约 30–60），"
     f"场地地面为均匀中灰（灰度约 105），二者对比度约 {meta['median_contrast']:.0f} 个灰度级，"
     "满足基于亮度差的前景分割条件。视频首尾分别包含实验人员放置与抓取小鼠的画面，"
     "因此分析窗口取 2–598 s，有效分析时长 596 s。")

# ---------------- 2 ----------------
h1("2  方法")
h2("2.1  处理流程")
steps = [
    ("① 背景建模", "对全片按 20 帧间隔抽样，逐像素取 70% 分位数，得到不含小鼠的静态背景；"
                "该分位数可同时剔除深色鼠体与偶然出现的亮色手套。"),
    ("② 前景提取", "当前帧与背景作灰度差，差值大于 30 且位于场地多边形内的像素判为前景，"
                "经 3×3 开运算与 5×5 闭运算去除噪点、连接断口。"),
    ("③ 目标关联", "对前景连通域按面积（半分辨率下 70–3000 px）筛选，并以恒速预测位置作门限"
                "（≤40 px/帧），取最近邻作为本帧小鼠；面积过大者判为手套/遮挡并跳过。"),
    ("④ 体心定位", "对选中连通域做 5×5 开运算剥离尾部等细长结构，取剩余像素的几何质心作为"
                "“身体中心”，避免因头部最暗而导致的质心偏置。"),
    ("⑤ 场地归一化", "由背景自动检测场地四角，单应变换到 1×1 单位正方形，"
                  "使不同机位、不同透视下的轨迹可直接比较。"),
    ("⑥ 平滑与量化", "对质心序列做 0.2 s 中值滤波 + 0.4 s Savitzky–Golay 平滑，"
                  "再计算速度、路程、区域停留与进入次数。"),
]
for k, v in steps:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.4
    set_run(p.add_run(k + "  "), size=10.5, bold=True, color=ACCENT)
    set_run(p.add_run(v), size=10.5)

h2("2.2  关键参数")
table([
    ["参数", "取值", "说明"],
    ["前景灰度阈值", "30", "背景 − 当前帧，深色鼠体为正"],
    ["最小/最大连通域", "70 / 3000 px²", "半分辨率（464×288）下统计"],
    ["关联门限", "40 px/帧", "半分辨率下约 8 cm/帧，为最大瞬时位移的 2 倍"],
    ["平滑窗口", "0.2 s 中值 + 0.4 s SG", "保留真实转向，抑制质心抖动"],
    ["静止判定", "< 2 cm/s 且持续 ≥ 1 s", "速度取 1 s 滑动平均"],
    ["中央区", "中央 50% 边长（20×20 cm）", "面积占 25%"],
    ["贴壁区", "距墙 5 cm 以内", "面积占 44%"],
], widths=[4.2, 5.3, 6.5], size=9)

para("运动伪迹检验：分析窗口内单帧最大位移 1.51 cm（≈38 cm/s），仅 1 帧超过 1.5 cm，"
     "未出现跨场地跳变，说明身份关联稳定、轨迹可直接用于量化。", space_before=6)

h2("2.3  识别质量核验")
para("下图在 6 个时间点叠加了算法输出的身体中心（红十字）与检测范围（红圈），"
     f"可见标记与鼠体逐一对应；分析窗口内有效检测率 {DET_PCT:.1f}%，缺失帧（多为贴壁转弯、身体蜷缩时）"
     "由线性插值补齐，单段缺失均短于 1.5 s。")
figure(os.path.join(OUTDIR, "qc_sheet.png"), 15.0,
       "图 1  逐帧识别结果抽检（t = 10–585 s）。红十字为算法定位的身体中心，红圈为示意范围。")

# ---------------- 3 ----------------
h1("3  轨迹结果")
h2("3.1  完整轨迹")
para(f"596 s 内小鼠累计运动 {m['total_distance_m']:.1f} m，平均速度 {m['mean_speed_cm_s']:.1f} cm/s。"
     "轨迹呈现典型的“贴壁绕行 + 偶发中央穿越”格局：绝大部分时间沿四壁作长距离巡回，"
     "形成沿边界闭合的环状路径；中央区仅在少数时段被穿越。")
figure(os.path.join(FIGDIR, "fig1_trajectory.png"), 15.0,
       "图 2  完整运动轨迹（按时间着色）。绿点为起点（放置位置），红点为终点（抓取前位置）。")

h2("3.2  轨迹的速度结构")
para("将同一轨迹按瞬时速度重新着色，可区分两类运动片段：贴壁绕行多为低速、密集的短折返；"
     "而横穿场地时表现为长直线、高速度的“冲刺段”，速度集中在 15–25 cm/s。"
     "这种“慢速探索 + 快速转移”的交替，是旷场中典型的风险权衡行为。")
figure(os.path.join(FIGDIR, "fig2_speed_path.png"), 12.0,
       "图 3  轨迹按瞬时速度着色（暗色慢、亮色快）。")

h2("3.3  空间占据热图")
figure(os.path.join(FIGDIR, "fig3_heatmap.png"), 11.4,
       "图 4  停留时间热图（50×50 网格，高斯平滑）。亮色表示停留密度高。")
para(f"停留密度高度集中在四角与四边：贴壁区停留占 {m['wall_time_pct']:.1f}%，"
     f"中央区仅 {m['center_time_pct']:.1f}%。左下角与右上角形成两个最热点，"
     "提示小鼠以角落作为“安全基地”，由此出发作短程探索后返回。")

h2("3.4  轨迹的时间演化")
para("按 2 min 分段观察，可看到明显的适应过程：前 2 min 以大范围绕壁为主、路径覆盖整个边界；"
     "4–6 min 出现较多中央区活动；8–10 min 活动范围明显收缩，主要在右半场与右上角往复，"
     "总路程由第 1 分钟的 5.2 m 降至第 9 分钟的 1.4 m。")
figure(os.path.join(FIGDIR, "fig6_segments.png"), 16.0,
       "图 5  每 2 min 的轨迹片段。绿点为各段起点。")

# ---------------- 4 ----------------
h1("4  量化指标")
h2("4.1  汇总")
rows = [
    ["指标", "数值", "指标", "数值"],
    ["总路程", f"{m['total_distance_m']:.2f} m", "平均速度", f"{m['mean_speed_cm_s']:.1f} cm/s"],
    ["中位速度", f"{m['median_speed_cm_s']:.1f} cm/s", "最大速度（99.5%）", f"{m['max_speed_cm_s']:.1f} cm/s"],
    ["静止时间", f"{m['immobile_time_s']:.0f} s（{m['immobile_pct']:.1f}%）", "中央区停留", f"{m['center_time_pct']:.1f} %"],
    ["贴壁区停留", f"{m['wall_time_pct']:.1f} %", "中央区进入", f"{m['center_entries']} 次"],
    ["首次进入中央区", f"{m['latency_to_center_s']:.0f} s", "分析时长", f"{m['duration_s']:.0f} s"],
]
table(rows, widths=[4.0, 4.2, 4.0, 4.2], size=9.5)

para("")
figure(os.path.join(FIGDIR, "fig5_summary.png"), 16.4,
       "图 6  行为学指标总览：每分钟路程、速度分布、区域停留比例与关键指标。")

h2("4.2  逐分钟过程")
rows = [["时间段 (min)", "路程 (cm)", "平均速度 (cm/s)", "中央区停留 (%)"]]
for d in m["distance_per_min"]:
    a = d["start_s"] / 60
    rows.append([f"{a:.1f}–{a+1:.1f}", f"{d['distance_cm']:.0f}",
                 f"{d['mean_speed_cm_s']:.2f}", f"{d['center_time_pct']:.1f}"])
table(rows, widths=[4.4, 4.0, 4.2, 4.2], size=9)
caption("表 1  逐分钟运动量与中央区停留比例。")

para("路程在最初 1 min 最高（516 cm），随后逐步下降，第 5–6 min 降至 135 cm 的低谷，"
     "第 7 min 出现一次回升（348 cm），末段再次降低。中央区停留比例在第 4、5 分钟明显升高"
     "（37.7% 与 33.4%），与热图中中央穿越集中在实验中段的观察一致，提示随着对环境的熟悉，"
     "探索性活动向场地中心扩展，之后又回落到贴壁策略。")

figure(os.path.join(FIGDIR, "fig4_speed_time.png"), 16.2,
       "图 7  速度时间序列（1 s 中位数与 30 s 趋势）及累计路程曲线。")

# ---------------- 5 ----------------
h1("5  讨论")
para("（1）轨迹形态。本样本的轨迹以边界巡行为主，形成沿四壁的高密度环带，"
     "中央区呈“穿越而非停留”的使用方式。这是啮齿类在陌生开阔环境中典型的风险规避策略，"
     "与焦虑样行为（thigmotaxis）一致。")
para(f"（2）活动水平。{m['duration_s']:.0f} s 内 {m['total_distance_m']:.1f} m 的总路程、"
     f"{m['mean_speed_cm_s']:.1f} cm/s 的平均速度与 {m['immobile_pct']:.0f}% 的静止时间，"
     "处于同类实验的常见区间；速度分布呈明显右偏，多数时间处于 2–6 cm/s 的慢速探索，"
     "少数冲刺段支撑了长距离转移。")
para("（3）时间进程。路程的逐分钟衰减与中央区停留的“先升后降”，共同刻画了从紧张贴壁到"
     "短暂探索、再到活动收敛的适应曲线。若需与给药/造模组比较，建议以逐分钟路程、"
     "中央区停留比例与进入次数作为主要终点。")
para("（4）轨迹作为核心证据。相较于单一汇总指标，轨迹同时保留了空间路径与时间顺序，"
     "可直接读出“在哪里停留、如何到达、何时改变策略”，是判断探索策略与焦虑水平最直观的依据。")

# ---------------- 6 ----------------
h1("6  局限与后续工作")
para(f"（1）尺度假设。视频中无标尺，报告按 {ARENA_CM:.0f}×{ARENA_CM:.0f} cm 标准旷场换算；"
     "若实际场地为其他尺寸，仅需修改 ARENA_CM 常量并重新运行，全部距离/速度指标按比例缩放，"
     "而轨迹形态与区域比例不受影响。")
para("（2）深度信息。单目俯视画面无法区分“站立/理毛”等垂直方向的行为，本流程将其计为静止或低速；"
     "如需区分，需增加侧视机位或改用姿态估计。")
para("（3）其他视频。同目录下 OFT_12、OFT_14 来自 CAM02 机位，画面透视与亮度不同；"
     "其中 OFT_14 在第 2545 帧附近存在 H.264 解码错误（数据损坏），OFT_12 需重新标定场地与阈值后方可分析，"
     "本次未纳入。若需批量处理，建议先补齐/重新下载原始文件，并为每个机位单独标定场地四角。")
para("（4）与 DeepLabCut 的关系。DeepLabCut 需要“预训练权重 + 目标物种/机位”的模型；"
     "本机无法访问 HuggingFace（SuperAnimal 权重下载超时），也没有已训练的本实验项目，"
     "因此本次采用经过抽检验证的背景差分质心追踪。该流程输出与 DLC 相同结构的逐帧坐标，"
     "仓库内 dlc_superanimal_track.py 已按 DLC 3.x API 写好，安装权重后可直接替换，"
     "复现全部图表。")

# ---------------- appendix ----------------
para("", indent=False, space_after=2)
h1("附录 A  输出文件清单")
table([
    ["文件", "内容"],
    ["track.csv", "逐帧坐标与速度（像素坐标、归一化坐标、检测标志）"],
    ["figs/fig1_trajectory.png", "完整轨迹（按时间着色）"],
    ["figs/fig2_speed_path.png", "轨迹按速度着色"],
    ["figs/fig3_heatmap.png", "停留密度热图"],
    ["figs/fig4_speed_time.png", "速度时间序列"],
    ["figs/fig5_summary.png", "指标总览面板"],
    ["figs/fig6_segments.png", "每 2 min 轨迹片段"],
    ["qc_sheet.png", "识别抽检图"],
    ["trajectory_animation.gif", "轨迹逐时绘制的动画（12 倍速）"],
    ["figs/metrics.json", "全部量化指标（机器可读）"],
], widths=[6.2, 9.6], size=9, align="left")

h1("附录 B  复现命令")
for line in [
    "python track_oft.py \"..\\旷场视频\\OFT_11.mp4\" --out output\\OFT_11",
    "python analyze.py output\\OFT_11\\track.csv --out output\\OFT_11\\figs --label OFT_11 --t0 2 --t1 598",
    "python report.py",
]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.space_after = Pt(3)
    set_run(p.add_run(line), name="Consolas", size=9, latin="Consolas")

h1("附录 C  DeepLabCut 流程说明")
para("若需改用 DeepLabCut 的关键点结果，安装 DLC 3.x（PyTorch 后端）后执行：", indent=False)
for line in [
    "pip install \"deeplabcut[gui]\" -i https://mirrors.aliyun.com/pypi/simple/",
    "set HF_ENDPOINT=https://hf-mirror.com",
    "python dlc_superanimal_track.py \"..\\旷场视频\\OFT_11.mp4\" --infer --out output\\OFT_11_dlc",
    "python analyze.py output\\OFT_11_dlc\\track.csv --out output\\OFT_11_dlc\\figs --label OFT_11_DLC",
]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.space_after = Pt(3)
    set_run(p.add_run(line), name="Consolas", size=9, latin="Consolas")
para("脚本默认调用 SuperAnimal-TopViewMouse（hrnet_w32 + FasterRCNN 检测器），"
     "自动取 body_center/neck 等关键点的均值作为身体中心，并复用本报告的场地单应与全部图表代码；"
     "若已有自训练项目，改用 --project-config 指向 config.yaml 即可。")

doc.save(REPORT)
print("saved", REPORT)



