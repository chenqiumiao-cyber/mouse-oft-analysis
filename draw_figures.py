# -*- coding: utf-8 -*-
"""绘制报告用示意图（PIL 矢量风格）。图片内不含标题，标题由 Word 图注承担。"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
OUT = os.path.dirname(os.path.abspath(__file__))

INK = (38, 50, 62)
GRAY = (105, 117, 130)
LINE = (52, 73, 94)
FILL = (238, 242, 247)
BLUE = (31, 111, 178)
LBLUE = (214, 228, 241)
ORANGE = (196, 106, 45)
LORANGE = (247, 228, 214)
GREEN = (58, 125, 92)
LGREEN = (222, 238, 230)
RED = (160, 42, 42)


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def text(d, xy, s, size=30, bold=False, fill=INK, anchor="la"):
    d.text(xy, s, font=f(size, bold), fill=fill, anchor=anchor)


def arrow(d, x1, y1, x2, y2, color=BLUE, w=6, head=18):
    d.line((x1, y1, x2, y2), fill=color, width=w)
    ang = math.atan2(y2 - y1, x2 - x1)
    for s in (-0.42, 0.42):
        d.line((x2, y2, x2 - head * math.cos(ang + s), y2 - head * math.sin(ang + s)),
               fill=color, width=w)


def fig1():
    W, H = 2400, 720
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    y0 = 400
    d.line((200, y0, 2200, y0), fill=LINE, width=8)
    arrow(d, 2150, y0, 2210, y0, LINE, 8, 26)

    nodes = [
        (400, "开放式笼具", "低约束 / 低精度", GREEN),
        (830, "IVC 笼盒", "微环境控制", GREEN),
        (1260, "束缚筒 / 固定器", "短时保定", ORANGE),
        (1690, "脑立体定位仪", "颅骨坐标", BLUE),
        (2050, "成像动物床", "纵向复现", BLUE),
    ]
    for x, name, sub, c in nodes:
        d.ellipse((x - 26, y0 - 26, x + 26, y0 + 26), fill="white", outline=c, width=6)
        d.ellipse((x - 12, y0 - 12, x + 12, y0 + 12), fill=c)
        d.line((x, y0 - 30, x, y0 - 90), fill=c, width=4)
        text(d, (x, y0 - 150), name, 32, True, LINE, "ms")
        text(d, (x, y0 - 96), sub, 25, False, GRAY, "ms")

    arrow(d, 320, 560, 2130, 560, ORANGE, 5, 20)
    text(d, (1225, 585), "约束强度、几何精度、操作可及性递增", 26, False, ORANGE, "ma")
    arrow(d, 2130, 650, 320, 650, GREEN, 5, 20)
    text(d, (1225, 675), "动物自主性、活动空间、社交结构递减", 26, False, GREEN, "ma")

    im.save(os.path.join(OUT, "fig1_spectrum.png"), dpi=(200, 200))


def fig2():
    W, H = 2400, 1560
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((330, 90, 1560, 1360), radius=24, fill=FILL, outline=LINE, width=7)

    d.rectangle((330, 90, 1560, 230), fill=LBLUE, outline=LINE, width=6)
    text(d, (600, 140), "送风静压箱  ·  HEPA H14  ·  均压", 30, True, BLUE)

    d.rectangle((330, 1220, 1560, 1360), fill=LORANGE, outline=LINE, width=6)
    text(d, (610, 1270), "排风歧管  ·  HEPA  ·  负压", 30, True, ORANGE)

    d.rectangle((430, 230, 500, 1220), fill=LBLUE, outline=LINE, width=5)
    d.rectangle((1210, 230, 1280, 1220), fill=LORANGE, outline=LINE, width=5)

    for cy in (290, 600, 910):
        d.rounded_rectangle((560, cy, 1150, cy + 250), radius=16, fill="white", outline=LINE, width=5)
        d.rectangle((545, cy - 26, 1165, cy + 16), fill=LBLUE, outline=LINE, width=5)
        d.rectangle((566, cy + 190, 1144, cy + 244), fill=(226, 214, 189), outline=(196, 178, 148), width=3)
        d.rectangle((1000, cy + 40, 1110, cy + 120), fill=(232, 240, 246), outline=LINE, width=4)
        d.line((1055, cy + 120, 1055, cy + 175), fill=LINE, width=10)
        text(d, (1075, cy + 55), "水瓶", 22, False, GRAY, "mm")
        text(d, (600, cy + 210), "垫料", 22, False, (120, 100, 70))
        text(d, (575, cy + 30), "+5 ~ +15 Pa", 22, False, BLUE)

        arrow(d, 500, cy + 40, 545, cy + 40, BLUE, 7, 18)
        arrow(d, 700, cy + 20, 700, cy + 150, BLUE, 4, 14)
        arrow(d, 900, cy + 20, 900, cy + 150, BLUE, 4, 14)
        arrow(d, 1144, cy + 235, 1210, cy + 235, ORANGE, 7, 18)
        arrow(d, 1245, cy + 235, 1245, cy + 300, ORANGE, 4, 14)

    arrow(d, 465, 190, 465, 260, BLUE, 8, 20)
    text(d, (300, 240), "新风 + 回风", 24, False, BLUE, "ra")
    arrow(d, 1245, 1180, 1245, 1245, ORANGE, 8, 20)

    lx, ly = 1660, 300
    d.rectangle((lx, ly, lx + 660, ly + 460), fill="white", outline=(200, 206, 214), width=3)
    text(d, (lx + 30, ly + 26), "结构要点", 30, True)
    items = [
        (BLUE, "送风：供气嘴 + 唇形密封圈，漏气即交叉污染"),
        (BLUE, "滤膜盖：0.2 µm 屏障 + 气流阻尼，决定换气阻力"),
        (ORANGE, "排风：后壁/底部负压抽吸，避免倒灌"),
        (GRAY, "层间距 150–180 mm：兼顾观察、抓取与气流"),
    ]
    for i, (c, s) in enumerate(items):
        yy = ly + 100 + i * 85
        d.rectangle((lx + 30, yy + 8, lx + 62, yy + 22), fill=c)
        text(d, (lx + 80, yy), s, 23, False, INK)

    im.save(os.path.join(OUT, "fig2_ivc.png"), dpi=(200, 200))


def fig3():
    W, H = 2400, 1600
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    # 底座与外框
    d.rounded_rectangle((300, 250, 2100, 1470), radius=30, fill=FILL, outline=LINE, width=6)
    # 后横梁
    d.rounded_rectangle((340, 1290, 2060, 1420), radius=12, fill=(215, 221, 229), outline=LINE, width=5)
    text(d, (390, 1332), "后横梁 / 立柱", 26, False, GRAY)

    # 操作臂立柱（先画，耳杆后画并加白色描边形成跨过效果）
    d.line((1760, 1400, 1760, 715), fill=LINE, width=14)
    d.rounded_rectangle((1690, 1290, 1830, 1400), radius=8, fill=(202, 210, 220), outline=LINE, width=5)

    # 耳杆
    for side in (-1, 1):
        knob_x = 520 if side < 0 else 1880
        tip_x = 1050 if side < 0 else 1350
        inner_x = knob_x + side * 48
        d.line((inner_x, 800, tip_x, 800), fill="white", width=26)
        d.line((inner_x, 800, tip_x, 800), fill=LINE, width=14)
        for i in range(1, 9):
            xx = inner_x + side * (i * 52)
            if abs(xx - 1760) < 40:
                continue
            if (xx - tip_x) * side > -34:
                break
            d.line((xx, 782, xx, 800), fill=GRAY, width=4)
        d.polygon([(tip_x, 778), (tip_x, 822), (tip_x + side * 105, 800)],
                  fill=LBLUE, outline=BLUE)
        d.ellipse((knob_x - 44, 756, knob_x + 44, 844), fill="white", outline=LINE, width=5)

    text(d, (330, 700), "耳杆（18°，0.1 mm 刻度）", 27, True, BLUE)
    text(d, (330, 866), "耳间零点", 25, False, GRAY)

    # 小鼠头（俯视，上为前）
    d.ellipse((1105, 600, 1295, 1010), fill=LGREEN, outline=GREEN, width=6)
    text(d, (1200, 1032), "小鼠头部（俯视）", 23, False, GREEN, "ma")
    d.ellipse((1185, 700, 1215, 730), fill=RED, outline="white", width=3)
    text(d, (1228, 742), "bregma", 22, True, (150, 30, 30))
    d.ellipse((1191, 890, 1209, 908), fill=(95, 95, 95))
    text(d, (1178, 884), "lambda", 22, False, GRAY, "ra")

    # 鼻夹 / 门齿杆 / 麻醉面罩
    d.rectangle((1140, 530, 1260, 566), fill=LORANGE, outline=ORANGE, width=5)
    d.line((1200, 566, 1200, 600), fill=ORANGE, width=8)
    text(d, (1272, 528), "门齿杆 + 鼻夹", 26, True, ORANGE)
    d.ellipse((1090, 468, 1310, 528), fill="white", outline=ORANGE, width=4)
    text(d, (1052, 470), "麻醉面罩（鼻锥）", 24, False, ORANGE, "ra")

    # 操作臂横臂（虚线，表示位于头顶上方）
    for x in range(1330, 1760, 48):
        d.line((x, 715, min(x + 26, 1760), 715), fill=LINE, width=8)
    # 电极
    d.line((1330, 715, 1218, 715), fill=RED, width=6)
    d.polygon([(1186, 700), (1186, 730), (1214, 715)], fill=RED)
    text(d, (1352, 648), "注射针 / 电极", 24, True, RED)

    text(d, (1848, 1150), "三维操作臂", 28, True, LINE)
    text(d, (1848, 1200), "AP / ML / DV", 24, False, GRAY)
    text(d, (1848, 1250), "分辨率 10 µm", 24, False, GRAY)

    # 坐标轴
    ax, ay = 400, 1235
    arrow(d, ax, ay, ax, ay - 150, LINE, 5, 16)
    arrow(d, ax, ay, ax + 150, ay, LINE, 5, 16)
    text(d, (ax - 20, ay - 196), "AP", 24, True, GRAY)
    text(d, (ax + 162, ay - 16), "ML", 24, True, GRAY)

    text(d, (300, 1520), "虚线横臂表示操作臂自后上方跨入，器械不直接接触颅骨表面；耳杆在设备上位于操作臂之下。",
         23, False, GRAY)
    im.save(os.path.join(OUT, "fig3_stereotaxic.png"), dpi=(200, 200))


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    print("done")
