# -*- coding: utf-8 -*-
"""Compact Word report for the phone-video trajectory (PHONE)."""
import json
import os

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from common import ARENA_CM, OUT, WS

INK = RGBColor(0x22, 0x2A, 0x33)
GRAY = RGBColor(0x66, 0x70, 0x7A)
ACCENT = RGBColor(0x1F, 0x55, 0x88)
SONG, HEI, LATIN = "宋体", "黑体", "Times New Roman"

STEM = "PHONE"
OUTDIR = os.path.join(OUT, STEM)
FIGDIR = os.path.join(OUTDIR, "figs")
REPORT = os.path.join(WS, "小鼠轨迹分析报告_手机视频.docx")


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


def para(text, size=11, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         space_after=6, indent=True, name=SONG, line=1.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    p.alignment = align
    if text:
        set_run(p.add_run(text), name=name, size=size, bold=bold, color=color)
    return p


def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    set_run(p.add_run(text), name=HEI, size=14.5, bold=True, color=ACCENT)
    pPr = p._element.get_or_add_pPr()
    bd = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "1F5588")
    bd.append(bottom)
    pPr.append(bd)


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    set_run(p.add_run(text), name=HEI, size=12, bold=True)


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(9)
    set_run(p.add_run(text), size=9, color=GRAY)


def figure(path, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(cap)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:fill"), color)
    tcPr.append(sh)


def table(rows, widths, header=True, size=9.5, align="center"):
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
            cell.width = Cm(widths[j])
    return t


def keep_table_together(t):
    trPr = t.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    trPr.append(tblHeader)
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
    for p in t.rows[-1].cells[0].paragraphs:
        p.paragraph_format.keep_with_next = False


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.4)
sec.top_margin = sec.bottom_margin = Cm(2.2)

style = doc.styles["Normal"]
style.font.name = LATIN
style.font.size = Pt(11)
style.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

m = json.load(open(os.path.join(FIGDIR, "metrics.json"), encoding="utf-8"))
meta = json.load(open(os.path.join(OUTDIR, "meta.json"), encoding="utf-8"))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(20)
p.paragraph_format.space_after = Pt(2)
set_run(p.add_run("小鼠位置识别与运动轨迹分析"), name=HEI, size=21, bold=True, color=ACCENT)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(14)
set_run(p.add_run("——手机视频 WIN_20261115_11_00_11_Pro.mp4"), name=HEI, size=11.5, color=GRAY)

table([
    ["视频文件", "WIN_20261115_11_00_11_Pro.mp4"],
    ["分辨率 / 帧率", "1920 × 1080 px / 29.15 fps"],
    ["视频时长", f"{meta['duration_s']:.1f} s（{meta['frames']} 帧）"],
    ["场地尺寸（假设）", f"{ARENA_CM:.0f} × {ARENA_CM:.0f} cm"],
    ["有效检测率", f"{meta['detected_fraction']*100:.0f} %"],
], widths=[5.2, 9.8], header=False, size=10)

h1("1  方法")
para("画面为俯视手机拍摄：红色围板、白色底板、黑色小鼠，三者对比强烈。相机固定，"
     "因此不依赖背景建模，而是逐帧按亮度分割——HSV 的 V 分量低于 85 判为小鼠，"
     "红色围板（V 约 130–200）与白底被排除；再以场地矩形为感兴趣区域（含 15 px 外扩，"
     "覆盖贴壁时的身体），经 5×5 开运算与 9×9 闭运算后取最大连通域。")
para("对连通域做 7×7 开运算剥离尾部，以剩余像素的几何质心作为身体中心；"
     "以恒速预测 + 最近邻（门限 70 px/帧）维持身份，短时丢失时沿用上一位置并在 15 帧后重新捕获。"
     "质心序列经 0.2 s 中值 + 0.4 s Savitzky–Golay 平滑后，按场地矩形归一化到 1×1 单位正方形，"
     "再计算速度、路程与区域停留。")
figure(os.path.join(OUTDIR, "qc_2.png"), 14.0,
       "图 1  识别抽检（左 25 s、右 100 s）。红十字为算法定位的身体中心。")

h1("2  轨迹结果")
figure(os.path.join(FIGDIR, "fig1_trajectory.png"), 12.8,
       "图 2  完整运动轨迹（按时间着色）。绿点为起点，红点为终点。")
para(f"134 s 内小鼠累计运动 {m['total_distance_m']:.2f} m，平均速度 {m['mean_speed_cm_s']:.1f} cm/s，"
     f"其中 {m['immobile_pct']:.0f}% 的时间处于静止（< 2 cm/s）。轨迹几乎完全贴着围板："
     f"贴壁区停留 {m['wall_time_pct']:.1f}%，中央区停留 {m['center_time_pct']:.1f}%（未进入）。"
     "路线为自左下角出发、沿左侧围板上行至左上角，再沿上侧围板移动到右上角，"
     "此后主要在左上角与上边往复。")
para("停留密度高度集中在左上角（图 3 中最亮点），该处同时是起点附近的角落；"
     "右上角为第二个次级热点。中央 50% 区域完全空白，说明整个观察期内小鼠未离开外周带。")
figure(os.path.join(FIGDIR, "fig3_heatmap.png"), 8.6,
       "图 3  停留时间热图（50×50 网格，高斯平滑）。")

h1("3  量化指标")
figure(os.path.join(FIGDIR, "fig5_summary.png"), 11.2,
       "图 4  指标总览：每分钟路程、速度分布、区域停留比例与关键指标。")
rows = [
    ["指标", "数值", "指标", "数值"],
    ["总路程", f"{m['total_distance_m']:.2f} m", "平均速度", f"{m['mean_speed_cm_s']:.1f} cm/s"],
    ["中位速度", f"{m['median_speed_cm_s']:.1f} cm/s", "最大速度（99.5%）", f"{m['max_speed_cm_s']:.1f} cm/s"],
    ["静止时间", f"{m['immobile_time_s']:.0f} s（{m['immobile_pct']:.1f}%）", "贴壁区停留", f"{m['wall_time_pct']:.1f} %"],
    ["中央区停留", f"{m['center_time_pct']:.1f} %", "中央区进入", f"{m['center_entries']} 次"],
    ["分析时长", f"{m['duration_s']:.0f} s", "检测帧数", f"{m['trajectory_points']}"],
]
caption("表 1  轨迹与行为学指标汇总。")
t = table(rows, [4.0, 4.2, 4.0, 4.2], size=9.5)
keep_table_together(t)
figure(os.path.join(FIGDIR, "fig4_speed_time.png"), 15.0,
       "图 5  速度时间序列与累计路程。运动呈“短时移动 + 长时间静止”的交替。")

h1("4  说明")
para(f"（1）尺度。画面中没有标尺，按 {ARENA_CM:.0f}×{ARENA_CM:.0f} cm 场地换算；"
     "若实际围板尺寸不同，只需修改 ARENA_CM 后重跑，轨迹形态与区域比例不受影响。")
para("（2）构图。手机画面底边恰好切在场地底缘，归一化时以可见范围为准；"
     "由于小鼠全程位于左、上两侧，该裁剪不影响轨迹与贴壁/中央判断。")
para("（3）行为解读。2.2 min 的短时观察中，小鼠未进入中央区、静止占比接近 60%，"
     "属于典型的高焦虑/低探索状态；若需与旷场标准流程（通常 5–10 min）比较，"
     "建议延长记录时间并保持相机与场地固定。")

doc.save(REPORT)
print("saved", REPORT)




