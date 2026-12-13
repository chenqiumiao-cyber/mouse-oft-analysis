# -*- coding: utf-8 -*-
"""生成《实验室小鼠放置装置结构分析与需小鼠实验的实验目的》Word 文档。"""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "实验室小鼠放置装置结构分析与实验目的.docx")

INK = RGBColor(0x22, 0x2A, 0x33)
GRAY = RGBColor(0x66, 0x70, 0x7A)
ACCENT = RGBColor(0x1F, 0x55, 0x88)
HEI = "微软雅黑"
SONG = "宋体"
LATIN = "Times New Roman"

doc = Document()

# ---------------------------------------------------------------- 页面设置
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.4)
sec.left_margin = Cm(2.6)
sec.right_margin = Cm(2.6)
sec.header_distance = Cm(1.3)
sec.footer_distance = Cm(1.3)
CONTENT_W = 15.8


def set_run_font(run, name=SONG, size=12, bold=False, color=INK, latin=LATIN):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)


def shade(el, color):
    """给段落或单元格加底色。"""
    pr = el.get_or_add_pPr() if el.tag.endswith("}p") else el.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    pr.append(shd)


def para_bottom_border(p, color="1F5588", size=8, space=6):
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def outline_level(p, level):
    pPr = p._p.get_or_add_pPr()
    lvl = OxmlElement("w:outlineLvl")
    lvl.set(qn("w:val"), str(level))
    pPr.append(lvl)


def add_rich(p, text, size=12, color=INK, bold=False, name=SONG):
    """支持 **加粗** 片段。"""
    for i, chunk in enumerate(text.split("**")):
        if not chunk:
            continue
        r = p.add_run(chunk)
        set_run_font(r, name=name, size=size, bold=(bold or i % 2 == 1), color=color)
    return p


def body(text, indent=True, size=12, space_after=6, align=WD_ALIGN_PARAGRAPH.JUSTIFY, name=SONG):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    p.alignment = align
    add_rich(p, text, size=size, name=name)
    return p


def bullet(text, size=12, indent_cm=0.9, marker="· "):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.45
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.left_indent = Cm(indent_cm + 0.75)
    pf.first_line_indent = Cm(-0.75)
    add_rich(p, marker + text, size=size)
    return p


def h1(text):
    p = doc.add_paragraph(style="Heading 1")
    pf = p.paragraph_format
    pf.space_before = Pt(18)
    pf.space_after = Pt(8)
    pf.keep_with_next = True
    pf.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, name=HEI, size=16, bold=True, color=ACCENT)
    outline_level(p, 0)
    para_bottom_border(p, "B7C6D6", 6, 4)
    return p


def h2(text):
    p = doc.add_paragraph(style="Heading 2")
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    pf.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, name=HEI, size=13.5, bold=True, color=INK)
    outline_level(p, 1)
    return p


def h3(text):
    p = doc.add_paragraph(style="Heading 3")
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    pf.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, name=HEI, size=12, bold=True, color=INK)
    outline_level(p, 2)
    return p


def caption(text, before=4, after=12):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.2
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_rich(p, text, size=10, color=GRAY, name=HEI)
    return p


def trimmed(path):
    """裁掉图片四周的空白，使同一插入宽度下的图内文字更大。"""
    from PIL import Image, ImageChops

    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 8 else 0)
    bbox = diff.getbbox()
    if not bbox:
        return path
    pad = 20
    box = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
           min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad))
    out = path.replace(".png", "_trim.png")
    im.crop(box).save(out)
    return out


def figure(path, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    shape = p.add_run().add_picture(trimmed(path), width=Cm(width_cm))
    # 去掉渲染器可能加上的图片边框
    pic = shape._inline.graphic.graphicData.pic
    ln = OxmlElement("a:ln")
    ln.set("w", "0")
    ln.append(OxmlElement("a:noFill"))
    pic.spPr.append(ln)
    caption(cap)


def set_cell_margins(table, top=60, bottom=60, left=100, right=100):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement("w:" + tag)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_borders(table, color="C3CCD6", sz=6):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def make_table(headers, rows, widths, font=9.5, cap=None):
    if cap:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(10)
        pf.space_after = Pt(4)
        pf.keep_with_next = True
        pf.line_spacing = 1.2
        add_rich(p, cap, size=10, color=INK, bold=True, name=HEI)

    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    set_borders(table)
    set_cell_margins(table)

    # 表格宽度
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(widths) / 2.54 * 1440)))
    tblW.set(qn("w:type"), "dxa")
    table._tbl.tblPr.append(tblW)

    # 布局固定
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)

    def fill_cell(cell, text, bold=False, color=INK, size=font, align=WD_ALIGN_PARAGRAPH.LEFT):
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = align
        pf = p.paragraph_format
        pf.space_before = Pt(2)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.15
        add_rich(p, text, size=size, color=color, bold=bold, name=HEI if bold else SONG)

    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        shade(c._tc, "1F5588")
        fill_cell(c, h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF),
                  align=WD_ALIGN_PARAGRAPH.CENTER)

    for ri, row in enumerate(rows):
        r = table.add_row()
        r._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for ci, val in enumerate(row):
            c = r.cells[ci]
            c.width = Cm(widths[ci])
            if ri % 2 == 1:
                shade(c._tc, "F2F5F8")
            fill_cell(c, str(val))

    # 前 3 行与后文保持同页，避免表头后只跟一两行就被分页
    for idx, row in enumerate(table.rows):
        if idx < 3:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    cp.paragraph_format.keep_with_next = True

    # 表格后留白
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    return table


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    set_run_font(run, name=SONG, size=9, color=GRAY)


# ---------------------------------------------------------------- 页眉页脚
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("实验室小鼠放置装置结构分析与实验目的")
set_run_font(r, name=HEI, size=9, color=GRAY)
para_bottom_border(hp, "D5DCE5", 4, 2)

fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("— ")
set_run_font(r, name=SONG, size=9, color=GRAY)
add_page_number(fp)
r = fp.add_run(" —")
set_run_font(r, name=SONG, size=9, color=GRAY)

# ---------------------------------------------------------------- 标题区
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after = Pt(4)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("实验室小鼠放置装置的结构分析")
set_run_font(r, name=HEI, size=21, bold=True, color=RGBColor(0x14, 0x2C, 0x45))

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("——兼论需要小鼠的实验的实验目的")
set_run_font(r, name=HEI, size=15, bold=False, color=ACCENT)

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(2)
p.paragraph_format.line_spacing = 1.4
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("结构组成 · 约束原理 · 关键参数 · 实验需求对照")
set_run_font(r, name=SONG, size=10.5, color=GRAY)
para_bottom_border(p, "1F5588", 8, 8)

# ---------------------------------------------------------------- 摘要
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(14)
p.paragraph_format.space_after = Pt(4)
r = p.add_run("摘  要")
set_run_font(r, name=HEI, size=11, bold=True, color=ACCENT)
p.paragraph_format.left_indent = Cm(0)

abstract = (
    "“放置”看似是实验准备中的一个动作，实际却是贯穿实验全周期的工程约束。本文把承载小鼠的装置归为三族："
    "以独立通风笼具（IVC）为代表的饲养类，以固定器、束缚筒为代表的保定类，以及以脑立体定位仪、动物床与麻醉面罩支架为代表的"
    "定位与成像类。文章按“结构组成—约束原理—关键参数—与实验的耦合”四条线索逐族拆解：饲养类回答长期居留中的微环境控制与"
    "饲养密度问题；保定类回答短时约束下的力分布、可及性与应激控制问题；定位与成像类回答毫米乃至微米级几何精度、麻醉气路与"
    "成像兼容性问题。在此基础上，把需要小鼠的实验按目的归为药效与药代、神经科学、疾病模型、影像、毒理与安全性评价、免疫与疫苗、"
    "遗传繁育、行为学等类别，逐类给出实验目的、典型读出与对应的装置结构需求，并用对照表、误差预算表与失效模式表把定性描述"
    "转化为可核查的工程条目。结论是：放置装置的可调性、几何精度与动物福利设计直接决定数据的可重复性与伦理合规性，"
    "应在实验设计阶段而非采购阶段被确定。"
)
for line in [abstract]:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_before = Pt(2)
    pf.space_after = Pt(8)
    pf.left_indent = Cm(0.4)
    pf.right_indent = Cm(0.4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_rich(p, line, size=10.5, color=RGBColor(0x33, 0x3D, 0x47))
    shade(p._p, "F3F6F9")

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.line_spacing = 1.4
p.paragraph_format.left_indent = Cm(0.4)
r = p.add_run("关键词：")
set_run_font(r, name=HEI, size=10.5, bold=True, color=INK)
r = p.add_run("实验动物；独立通风笼具；保定器；脑立体定位仪；动物福利；3R 原则")
set_run_font(r, name=SONG, size=10.5, color=RGBColor(0x33, 0x3D, 0x47))

# ================================================================ 1
h1("1  引言：问题界定与分析框架")

h2("1.1  三种时间尺度上的“放置”")
body(
    "小鼠从进入实验设施到处死，绝大部分时间都处在某个“放置装置”之中。按停留时间与约束强度，可以把这些装置分为三个层次。"
)
body(
    "**长期居留（数天至数月）**：IVC 笼盒、开放式笼具、代谢笼。核心矛盾是微环境与社交结构——温度、湿度、氨、二氧化碳、"
    "气流、噪声、光照，以及群养还是单笼。这类装置几乎不限制动物活动，却决定了动物的基线状态。",
    indent=True,
)
body(
    "**短时约束（数分钟至数小时）**：固定器、束缚筒、平板固定板。核心矛盾从“环境”转为“可及性”——把尾部、腹侧、颈部或"
    "头部稳定地暴露给操作者，同时把应激与机械损伤压到最低。"
)
body(
    "**精密定位（数十分钟至数小时）**：脑立体定位仪、手术固定板、MRI/PET 动物床、麻醉面罩支架。核心矛盾不再是“固定”，"
    "而是“可重复的几何关系”：颅骨坐标、体位、气路与成像视野必须能被复现。"
)
body(
    "这三个层次不是彼此并列的产品类别，而是一条约束强度递增的连续谱（图 1）。同一台实验往往跨越两层：立体定位注射同时依赖"
    "麻醉面罩（保定与气路）与定位仪（几何），纵向成像同时依赖动物床（几何与兼容）与保温（生理）。因此，把“放置装置”当作"
    "一个整体来分析，比按产品目录分类更接近实验现场。"
)
h2("1.2  六维分析框架")
body(
    "为避免“结构分析”退化为零件罗列，本文用六个维度评价任一放置装置（表 1）。前三项决定动物“能否承受”，后三项决定数据"
    "“能否复现”。任何一次选型或改造，都可以转化为这六个维度上的取舍。"
)
make_table(
    ["维度", "观察点", "失效后的后果"],
    [
        ["约束自由度", "可转身、理毛、伸展的程度；固定点数量与位置", "过度约束引起应激与体温下降；约束不足则操作失败"],
        ["操作可及性", "尾部、腹侧、颈部、颅顶能否稳定暴露", "反复调整延长操作时间，增加损伤与应激"],
        ["力学安全", "接触压力、压迫时长、边缘圆角、局部压强", "压迫性损伤、气道梗阻、静脉回流受阻"],
        ["几何精度", "零点定义、刻度分辨率、重复定位一致性", "坐标偏差导致核团错位，组间数据不可比"],
        ["环境控制", "温湿度、换气、氨与二氧化碳、噪声、光照", "微环境波动使表型漂移，重复实验失败"],
        ["清洁与人机工效", "可拆洗性、耐灭菌性、视野与照明、单手操作", "交叉污染；操作者疲劳导致操作变异"],
    ],
    [3.0, 6.4, 6.2],
    font=9.5,
    cap="表 1  放置装置的六维评价框架",
)
figure(os.path.join(HERE, "fig1_spectrum.png"), 14.8,
       "图 1  小鼠放置装置的约束强度谱：从左至右，约束强度与几何精度上升，动物自主性下降")

h2("1.3  两条底线：3R 与标准化")
body(
    "其一是 3R 原则（替代、减少、优化）。装置设计应服务于“减少动物数量、优化操作体验”：更好的固定意味着更短的操作时间、"
    "更低的失败率与更少的重复实验。其二是标准化。装置的可调部件越多，越需要配套的标准操作规程（SOP）与校准记录，"
    "否则“可调”会迅速变成“不可比”。本文所给参数为工程典型值，选型时应以设备说明书、现行国家标准与本机构福利伦理审查意见为准。"
)

# ================================================================ 2
h1("2  饲养类放置装置：IVC 笼具与笼架")

h2("2.1  系统层级与可控性梯度")
body(
    "饲养系统的层级是：设施→饲养间→笼架→笼盒→笼内微环境。层级越低，可控性越差，因为每一级都会引入梯度。房间换气次数再高，"
    "笼盒内的实际换气仍取决于滤膜盖开孔率、供气嘴密封与笼内装载量。理解这一点，就能解释为什么同一房间、同一笼架上的动物"
    "仍会出现表型差异。"
)

h2("2.2  笼盒的结构解剖")
body("小鼠 IVC 笼盒通常由四部分构成，每一部分都对应一个可分析的结构问题。")
body(
    "**底盒**：透明聚砜（PSU）或聚碳酸酯（PC）注塑，底面积约 500–600 cm²（常见外形 300 mm×190 mm），高 120–140 mm，"
    "壁厚 2–3 mm，底部设堆叠筋与圆弧过渡。圆角半径过小会形成清洁死角，过大则削弱刚度；堆叠筋决定笼架上的稳定性与"
    "气流通道。"
)
body(
    "**笼盖**：不锈钢丝网（丝径 1.5–2.5 mm，栅距 6–8 mm），集成饲料槽与水瓶插孔。栅距需同时满足“不逃逸”与“不卡头、卡肢”，"
    "这是幼鼠与成鼠需要不同笼盖的原因。"
)
body(
    "**滤膜盖与滤片**：0.2 µm 级疏水滤膜，既是微生物屏障，也是气流阻尼。滤膜的有效面积直接决定笼内换气阻力；滤膜受潮或"
    "被垫料粉尘堵塞时，换气量下降而外观几乎无变化，是最容易被忽视的失效点。"
)
body(
    "**附件**：水瓶（玻璃或 PP，200–250 mL，不锈钢 304 饮水嘴）、垫料（玉米芯或木屑，厚 5–10 mm）、笼卡与标识。"
    "材料上，PSU 可耐 121–134 ℃ 反复高压灭菌且抗应力开裂，是长期主力；PC 透明度更好，但在碱性清洁剂与反复灭菌下易开裂；"
    "PP 耐化学性最好但半透明，不利于观察。"
)

h2("2.3  笼架与通风结构")
body(
    "IVC 笼架本质上是一台“分布式空调”：新风经初效、中效过滤后由 HEPA H14 送入笼架静压箱，再通过每个笼位的供气嘴与笼盖接口"
    "进入笼内；回风从笼盒后壁或底部经排风歧管汇集，经 HEPA 后排出（图 2）。"
)
body("从结构角度看，有四个部位决定了系统性能：")
bullet("**供气嘴与笼盒的对接密封**（O 形圈或唇形密封）。漏气不仅造成笼内换气不足，还会因相邻笼位压差而形成交叉污染路径。")
bullet("**静压箱的均压设计**。它决定同一笼架上下层、前后列换气量的一致性；层间偏差宜控制在 ±15% 以内，否则“笼位效应”会"
       "掩盖处理效应。")
bullet("**排风歧管的负压梯度**。梯度不足时，开门、换笼等扰动会造成瞬时倒灌。")
bullet("**层间距与层板倾角**（常见 150–180 mm）。它同时影响观察、抓取与气流组织，过小会使操作者不得不把手臂伸入笼架，"
       "增加扰动与污染风险。")
body(
    "典型运行参数为：笼内换气 15–25 次/h，笼内断面风速 0.1–0.2 m/s，笼内相对饲养间正压约 5–15 Pa，饲养间噪声 ≤60 dB(A)，"
    "温度 20–26 ℃，相对湿度 40%–70%，氨浓度 ≤14 mg/m³，明暗周期 12/12 或 10/14 h，小鼠笼内照度 15–20 lx。"
)
figure(os.path.join(HERE, "fig2_ivc.png"), 14.8,
       "图 2  IVC 笼架的气流组织：送风静压箱—供气嘴—笼盒—排风歧管，蓝色为送风、橙色为排风")

h2("2.4  结构如何影响实验结果")
body("饲养装置对实验的影响，多数不是通过“坏掉”实现的，而是通过系统性的位置差异与操作差异实现的。")
body(
    "**笼位效应**：不同层位存在温度、光照与换气差异。同一实验的动物应随机分布或定期轮转笼位，并在统计分析中把笼位作为"
    "随机因素，否则处理效应与位置效应会混淆。"
)
body(
    "**群养与单笼**：群养降低应激，但引入社会等级、资源竞争与咬伤；术后、植瘤或攻击性雄鼠需要单笼，而单笼又会提高应激"
    "与能量消耗。这一取舍应在实验设计时明确，而不是在动物出现打斗后临时调整。"
)
body(
    "**操作干扰**：换笼、称重、给药都是“打开微环境”的动作，频率与时段应固定。小鼠对 20 kHz 以上超声敏感，笼具搬运与"
    "金属碰撞产生的噪声常被低估；这些噪声不会出现在实验记录里，却会进入行为学与内分泌数据。"
)
body(
    "**特殊笼具**：代谢笼的粪尿分离结构、跑轮、食物浪费控制装置会改变摄食与活动模式。能量代谢实验应先做笼具适应，"
    "再开始采样。"
)
make_table(
    ["参数", "典型范围", "结构或运行依据", "偏离后的影响"],
    [
        ["笼底面积", "500–600 cm²（300×190 mm）", "饲养密度与福利要求", "密度过高：攻击、应激、伤口"],
        ["笼盒高度", "120–140 mm", "站立、筑巢、伸展", "过低：刻板行为、脊柱姿态异常"],
        ["笼内换气", "15–25 次/h", "滤膜阻力、供气量与静压", "不足：氨与二氧化碳蓄积"],
        ["笼内风速", "0.1–0.2 m/s", "送风均匀性与笼内体积", "过高：冷应激、眼鼻刺激"],
        ["笼内压差", "+5 ~ +15 Pa", "送排风平衡与密封", "负压：污染物倒灌、气味外溢"],
        ["层间距", "150–180 mm", "观察、抓取与气流", "过小：操作扰动大、可视性差"],
        ["噪声", "≤60 dB(A)", "笼架结构、搬运方式", "应激、听阈损伤、行为改变"],
        ["笼内照度", "15–20 lx", "灯具布置与笼位", "过强：视网膜损伤、活动抑制"],
    ],
    [3.2, 5.0, 4.2, 3.2],
    font=9.5,
    cap="表 2  饲养类装置的关键结构参数与影响",
)

# ================================================================ 3
h1("3  保定类放置装置：固定器与束缚筒")

h2("3.1  分类与适用场景")
body("保定装置按约束方式可分为五类，选择依据是“需要暴露哪个部位”与“需要多长操作时间”。")
bullet("**圆筒式（含锥形头端）**：最常用。适用于尾静脉注射、尾尖或颌下采血、腹腔注射与体表操作；尾部与背侧可及，腹侧不可及。")
bullet("**侧开式或可开合筒**：筒壁可打开，便于放置与取出，减少“倒提”造成的应激，适合未经训练的动物。")
bullet("**平板束缚式**：四肢固定于板面，适用于需要稳定腹侧或背侧视野的操作，如显微注射、皮肤实验与部分成像。")
bullet("**颈项暴露式**：用于颈部操作，需重点评估气道压迫与颈部血管受压风险，不作为常规首选。")
bullet("**徒手或手套保定**：仅适用于数秒至数十秒的操作，重复性依赖操作者经验，难以标准化。")

h2("3.2  圆筒式固定器的结构解剖")
body(
    "圆筒式固定器的结构可以拆成五个部分，每一部分都对应一个明确的约束或安全功能。"
)
body(
    "**筒体**：透明 PC 或 PMMA，内径 25–40 mm（按 20–30 g 小鼠选型），长 80–120 mm。内壁需抛光，避免毛发黏附与擦伤；"
    "筒体透明度决定了能否在操作中观察呼吸与黏膜颜色。"
)
body(
    "**头端**：锥形收口，前端开通气孔阵列（孔径 2–3 mm，开孔率建议不低于 15%），保证口鼻不被封闭。锥角过大时，"
    "前端会压迫眼球与门齿；锥角过小时，动物头部容易在筒内转动。"
)
body(
    "**尾端与推杆**：开口配可调推杆或锁止环，用于限制前后移动。推杆端面应为圆弧或软质，避免顶压会阴与会阴部血管；"
    "限位结构比“手感”更可靠。"
)
body(
    "**底座与支架**：提供 0°–30° 倾角，使尾部静脉充盈；常配保温垫或红外灯。倾角过大时，腹腔脏器对膈肌形成压迫，"
    "短时使用也应注意。"
)
body(
    "**附属结构**：尾部透射照明、酒精棉、止血材料。透射光可显著提高尾静脉注射的一次成功率，其价值常被低估。"
)

h2("3.3  力学与生理约束")
body(
    "保定的本质是“用筒壁的反力抵消动物的自主运动”。由此产生三个风险点，它们都可以在结构上被量化。"
)
body(
    "**径向压迫**：筒径过小会限制胸廓扩张，30 min 内即可见呼吸频率下降；尾静脉回流受阻还会使注射失败率上升。"
    "因此选型的第一原则是“按体重分档”，而不是“一筒通用”。"
)
body(
    "**轴向挤压**：推杆过度推进可造成脊柱过伸与内脏压迫。合适的判据是“动物不能转身”，而不是“越紧越好”。"
)
body(
    "**体温流失**：束缚状态下产热减少、体表暴露增加，环境温度低于 22 ℃ 时低体温风险明显。保温不是舒适性配置，"
    "而是数据质量的组成部分。"
)

h2("3.4  应激控制与适应训练")
body(
    "束缚应激在 15–30 min 内即可引起血浆皮质酮显著升高，并影响血糖、心率与免疫指标。可行的措施包括：连续 3–5 d、"
    "每日 5–10 min 的适应训练；单次束缚一般不超过 30–60 min，超时需中间释放；遮光与降噪；尾部预温至约 30–34 ℃ 以提高"
    "静脉充盈（须避免烫伤）；以及把挣扎强度、呼吸、黏膜颜色与体温纳入观察记录，作为人道终点的判据。"
)
make_table(
    ["结构要素", "设计要点", "主要风险", "对策"],
    [
        ["筒体直径", "按体重分三档以上（20–30 g 用 25–40 mm）", "过紧压迫胸廓、回流受阻", "分档选型、操作前称重"],
        ["头端开孔", "孔径 2–3 mm，开孔率 ≥15%", "通气不足、遮挡口鼻", "孔阵列设计、使用前检查"],
        ["尾端推杆", "可调、限位、端面圆钝", "脊柱过伸、会阴压迫", "机械限位＋软质端头"],
        ["锁止机构", "单手可操作、快速释放", "动物挣脱、夹伤", "快拆结构、定期检查"],
        ["底座倾角", "0°–30° 可调", "体位性低血压、脏器压迫", "短时使用、逐步调整"],
        ["保温结构", "加热垫或红外灯，37±1 ℃", "低体温或烫伤", "温控与体温反馈"],
    ],
    [3.0, 6.2, 3.6, 2.8],
    font=9.5,
    cap="表 3  保定装置的结构要素、风险与对策",
)

# ================================================================ 4
h1("4  定位与成像类放置装置")

h2("4.1  坐标原理：三个点定义一个刚体")
body(
    "立体定位的前提，是把颅骨当作刚体：双侧耳杆确定 ML 轴与耳间零点，门齿杆与鼻夹把颅骨调至水平（bregma 与 lambda 的"
    "背腹向高度差接近零），由此建立 AP、ML、DV 三轴坐标。小鼠常用 18° 耳杆，门齿杆置于 0 mm 附近，以 bregma 与 lambda "
    "等高为准；成年 C57BL/6 小鼠 bregma–lambda 距离约 4.2 mm，可作为颅骨水平的快速校验值。"
)
body(
    "这里有一个容易被忽略的工程事实：坐标不是绝对的，而是相对于“本台设备、本次装夹”的。耳杆角度、门齿杆高度、动物体重"
    "与颅骨厚度都会改变同一核团的读数。文献坐标只能作为起点，最终必须用组织学或影像验证注射位点。"
)

h2("4.2  结构解剖")
body(
    "一套小鼠脑立体定位仪可以拆成六个子系统（图 3）。理解它们之间的耦合，比记住型号更重要。"
)
body(
    "**底座与立柱**：铸铁或厚不锈钢 U 形底座，质量大、重心低，配减振垫。底座刚度不足时，钻孔的轴向力会让整个框架微动，"
    "这类误差不会出现在刻度上，却会出现在切片里。"
)
body(
    "**耳杆组件**：左右对称，带 0.1 mm 刻度与微调螺旋，尖端锥角与 18° 适配小鼠外耳道。弹簧或螺旋加载需控制插入深度，"
    "过度插入会损伤鼓膜，过浅则动物头部可左右晃动。"
)
body(
    "**门齿杆与鼻夹**：门齿杆托住上颌门齿，鼻夹压住鼻骨前端，二者共同锁定颅骨俯仰角。鼻夹压力以“不滑动”为限，"
    "压力过大会压迫鼻腔与气道，表现为呼吸变浅、黏膜发绀。"
)
body(
    "**三维操作臂**：粗调（手动滑台）加微调（丝杠或楔形机构），分辨率 10 µm 级；末端夹持注射针、电极、光纤或玻璃微电极。"
    "粗调与微调分离，是为了在接近靶点时避免“一拧就过”。"
)
body(
    "**适配器与附件**：小鼠适配器（0–25 g）、保温垫、手术灯、吸引器。适配器的作用是把不同体型的动物放到同一参考平面上，"
    "其厚度误差会直接进入 DV 坐标。"
)
body(
    "**麻醉面罩支架**：鼻锥（死腔宜小于 5 mL）、同轴气路、废气回收接口。面罩与定位仪共享底座可减少管路牵拉造成的位移，"
    "这一细节对长时间手术尤其重要。"
)

figure(os.path.join(HERE, "fig3_stereotaxic.png"), 15.2,
       "图 3  小鼠脑立体定位仪的俯视结构：耳杆定 ML 轴与耳间零点，门齿杆与鼻夹调平颅骨，三轴操作臂完成 AP/ML/DV 定位")
h2("4.3  误差预算：从零件精度到核团边界")
body(
    "立体定位的实际误差不是单一零件的精度，而是“零点—水平—钻孔—进针—呼吸”的串联（表 4）。以小鼠为例，丘脑底核等核团"
    "直径约 0.5 mm；若累计误差达到 0.3 mm，已接近核团边界。因此，方法学部分应报告耳杆角度、门齿杆高度、体重范围与品系，"
    "而不只是给出 AP/ML/DV 三个数字。"
)
make_table(
    ["误差源", "典型量级", "控制手段"],
    [
        ["耳杆对称性与耳间零点", "0.05–0.10 mm", "定期做左右对称校准；两侧插入深度一致"],
        ["颅骨水平（bregma–lambda 高度差）", "0.05 mm", "门齿杆微调；用水平仪或坐标读数复核"],
        ["钻孔偏心与骨屑", "0.10–0.20 mm", "慢速钻、标记点、显微镜下操作、及时清理"],
        ["呼吸与脉搏搏动", "0.05–0.20 mm", "加深麻醉、机械通气、等待读数稳定后再进针"],
        ["进针深度与留针", "0.05–0.10 mm", "微量注射泵、慢速进针、留针 5–10 min"],
        ["累计（均方根估计）", "0.20–0.40 mm", "术后组织学或影像验证注射位点"],
    ],
    [5.6, 4.2, 5.8],
    font=9.5,
    cap="表 4  立体定位的误差源与量级（小鼠）",
)

h2("4.4  动物床与成像兼容性")
body(
    "成像类装置的要求随模态而变，但可以归为四组约束：非磁性、空间、生理与重复定位。"
)
bullet("**非磁性**：MRI 环境禁用铁磁材料。床体与固定件宜用 PEEK、玻璃纤维、尼龙、陶瓷；螺钉、卡扣、弹簧都需逐一核查。")
bullet("**空间**：床体外形需适配孔径（小鼠全身成像常用 38–72 mm 内径的线圈或孔径），固定件不得遮挡感兴趣区，"
       "也不得在视野内产生伪影。")
bullet("**生理**：麻醉管路、加热、呼吸门控、体温与心率监测需与扫描同步；管路长度与死腔会影响麻醉深度的时间常数。")
bullet("**重复定位**：同一动物多次成像需头板或耳杆加基准标记（fiducial）实现配准，体位差异宜小于 1 mm；"
       "否则纵向比较的是“体位变化”而不是“病情变化”。")
body(
    "运动伪影是成像质量的主要敌人。除门控外，固定件的刚度与阻尼同样关键：刚性过强会把呼吸运动直接传递到颅骨，"
    "刚性不足则整体漂移。这是一个需要实验校准的折中，而不是越紧越好。"
)

h2("4.5  麻醉气路的结构细节")
body(
    "鼻锥与面罩的密封性直接决定麻醉深度的稳定性；死腔过大会造成二氧化碳蓄积与诱导延迟；废气应经活性炭或负压回收，"
    "操作者暴露浓度需低于职业接触限值。异氟烷维持浓度通常为 1.5%–2.5%，氧流量 0.3–1 L/min，具体随品系、年龄、体温"
    "与手术阶段调整。气路的结构缺陷往往以“麻醉不稳”的形式出现，却常被误判为动物个体差异。"
)

# ================================================================ 5
h1("5  三类装置的结构对照")
body(
    "把三类装置放在同一张表里比较，可以看出它们其实在回答三个不同的问题：如何长期维持一个稳定的微环境、如何短时暴露"
    "一个特定部位、如何长期复现一个几何关系（表 5）。"
)
make_table(
    ["维度", "饲养类（IVC）", "保定类（固定器）", "定位与成像类"],
    [
        ["功能定位", "长期居留与微环境控制", "短时约束与部位暴露", "精密定位与体位复现"],
        ["停留时间", "数天至数月", "数分钟至数小时", "数十分钟至数小时"],
        ["约束自由度", "低（几乎不限制活动）", "中至高（限制整体活动）", "高（骨骼级刚性固定）"],
        ["关键结构", "笼盒、滤膜盖、供气嘴、笼架风道", "筒体、锥形头端、推杆、底座", "底座、耳杆、门齿杆、三轴臂、动物床"],
        ["关键参数", "换气次数、压差、密度、层间距", "内径、开孔率、倾角、时长", "零点、分辨率、误差、磁兼容性"],
        ["主要风险", "微环境波动、笼位效应", "应激、压迫、低体温", "坐标偏差、运动伪影、麻醉意外"],
        ["典型实验", "给药、观察、繁育、代谢", "注射、采血、灌胃、皮肤操作", "定位注射、电生理、MRI/PET/CT"],
    ],
    [2.8, 4.4, 4.3, 4.3],
    font=9.2,
    cap="表 5  三类放置装置的结构与功能对照",
)

# ================================================================ 6
h1("6  需要小鼠的实验及其目的")

h2("6.1  为什么是小鼠")
body(
    "小鼠基因组与人类高度同源，繁殖周期短，品系背景一致，体型小便于群体饲养与全身成像，基因编辑与 Cre-loxP 工具成熟，"
    "且已有大量历史数据可供比较。这些优势同时构成了对装置的要求：体型小意味着绝对误差容限小；品系一致意味着环境差异"
    "更容易被检出，而不是被遗传背景掩盖。"
)

h2("6.2  实验目的应当怎么写")
body(
    "一个可执行的实验目的应包含五个要素：科学问题（未知是什么）、对象（品系、性别、年龄、样本量）、干预（剂量、途径、时程）、"
    "读出（行为、影像、生化或组织学指标）、判据（达到何种差异可支持结论）。缺少任一要素，装置选型就失去依据。"
)
body("三个示例可以说明这种写法与装置需求之间的关系：")
bullet("“评价化合物 X 对 LPS 诱导急性肺损伤的保护作用”：C57BL/6J 雄性小鼠，X 设三个剂量，腹腔注射，24 h 后检测"
       "支气管肺泡灌洗液炎症细胞与肺湿干重比。→ 需要保定与腹腔注射的稳定可及性，避免胸腹受压。")
bullet("“确定病毒载体在 M1 运动皮层的有效注射坐标与扩散范围”：立体定位微量注射，免疫荧光验证。→ 需要立体定位仪与"
       "麻醉气路，且必须报告耳杆角度与门齿杆高度。")
bullet("“建立患者来源异种移植（PDX）模型并评估药物敏感性”：皮下接种，每周两次测量瘤径，终点取瘤做病理与测序。"
       "→ 需要单笼饲养、重复保定测量与规范的安乐死流程。")

h2("6.3  按目的分类的实验与装置需求")
body(
    "下面按目的把需要小鼠的实验分为九类。分类的依据不是学科，而是“对放置装置提出了什么结构要求”——同一学科的实验"
    "可能落在不同类别，不同学科的实验也可能共享同一套装置。"
)

h3("（1）药效学与药代动力学")
body(
    "目的是确定剂量—效应关系、暴露量（Cmax、AUC）、组织分布与治疗窗。典型操作包括灌胃、尾静脉或腹腔注射、多次采血"
    "（尾尖、颌下、眶后或心脏）与组织取材。装置需求集中在“尾部与腹侧的可及性、胸腹不受压、尾静脉充盈”，"
    "以及连续采血时的导管保护（系绳或弹簧护套），使动物在采血间期仍能在笼内自由活动。"
)
h3("（2）神经科学")
body(
    "目的是解析特定环路或核团在行为与疾病中的作用，完成干预（病毒载体、药物、细胞、光遗传或化学遗传）与记录"
    "（在体电生理、钙成像、光纤记录）。装置需求是立体定位仪的精度与重复性、稳定的麻醉气路、颅窗或头板，"
    "以及术后保温与镇痛。慢性植入还需考虑植入体高度与行为箱、成像设备的兼容。"
)
h3("（3）疾病模型")
body(
    "目的是复现人类疾病的病理与表型，评价机制或干预。代表模型包括肿瘤（皮下、原位、PDX、转移）、代谢（链脲佐菌素、"
    "饮食诱导肥胖、胰岛素钳夹）、心血管（冠状动脉结扎、血管紧张素Ⅱ泵）、呼吸（卵清蛋白致敏、烟雾与吸入暴露）、"
    "消化（DSS 结肠炎）、神经（大脑中动脉闭塞、脊髓损伤）以及骨与眼科模型。装置需求覆盖手术固定板与保温、显微操作台、"
    "原位接种所需的立体定位、代谢笼、跑台与染毒舱。"
)
h3("（4）影像")
body(
    "目的是无创、纵向地观察结构与功能，用同一动物获得时间序列，从而减少动物用量（符合 3R）。装置需求是非磁性动物床、"
    "适配的线圈、呼吸门控、稳定的麻醉与体温控制、可重复的体位与基准标记；双光子成像还需要颅窗与头固定。"
)
h3("（5）毒理与安全性评价")
body(
    "目的是确定未观察到有害作用的剂量（NOAEL）、靶器官与可逆性。装置需求包括吸入染毒系统（全身或鼻暴露）、"
    "代谢笼（粪尿分离收集）、植入式给药泵（如渗透压泵）、以及行为与生理监测。鼻暴露塔的结构决定了气溶胶在鼻腔的"
    "沉积分布，是这类实验中最容易被忽视的结构变量。"
)
h3("（6）免疫与疫苗")
body(
    "目的是评价免疫原性、保护效力与免疫机制。装置需求是注射与采血的稳定保定、攻毒途径（鼻腔、气溶胶或腹腔）的专用"
    "固定与回收装置，以及脾、淋巴结取材时的规范操作。"
)
h3("（7）遗传、繁育与品系维持")
body(
    "目的是基因型鉴定、生物净化、表型筛查与胚胎移植。装置需求包括剪尾或耳组织取样时的短时保定、耳标或芯片植入、"
    "屏障环境下的 IVC 与隔离器。这类实验的“放置”时间最长，微环境质量直接决定繁育性能与表型稳定性。"
)
h3("（8）行为学")
body(
    "目的是评估学习记忆、焦虑与抑郁样行为、运动能力、社交与疼痛。装置需求是行为箱（旷场、高架十字迷宫、水迷宫、"
    "恐惧条件化、三箱社交）、隔音与照明控制、摄像与追踪系统，以及动物转运与适应环节。行为装置对“放置”的要求"
    "与饲养装置相反：需要动物自由活动，同时保证环境线索的一致性。"
)
h3("（9）器械、材料与教学")
body(
    "目的是评价植入物、导管、传感器与给药系统的安全性与性能，或培训手术技能。装置需求是手术固定、立体定位、"
    "无菌台与成像兼容性。这类实验往往同时涉及“器械放在动物身上”和“动物放在装置上”两个方向的结构问题。"
)
make_table(
    ["类别", "核心目的", "关键读出", "装置与结构要点"],
    [
        ["药效与药代", "剂量—效应、暴露量与治疗窗", "血药浓度、瘤体积、生存期", "分档固定器、尾部可及、导管保护"],
        ["神经科学", "环路与核团的功能因果", "注射位点、电生理、钙信号", "立体定位仪、麻醉气路、颅窗或头板"],
        ["疾病模型", "复现病理并评价干预", "病理评分、影像、生化", "手术固定板、保温、代谢笼、染毒舱"],
        ["影像", "无创纵向观察结构与功能", "体积、信号、连接、示踪", "非磁性动物床、线圈、门控、基准标记"],
        ["毒理与安全性", "NOAEL、靶器官、可逆性", "体重、血液学、组织病理", "吸入染毒系统、代谢笼、植入泵"],
        ["免疫与疫苗", "免疫原性与保护效力", "抗体滴度、中和、保护率", "注射保定、采血、攻毒装置"],
        ["遗传与繁育", "基因型、净化与表型筛查", "基因型、繁育性能、表型", "屏障 IVC、隔离器、短时取样保定"],
        ["行为学", "学习记忆、情绪、运动与社交", "路程、停留时间、正确率", "行为箱、隔音与照明、追踪系统"],
        ["器械与教学", "安全性与性能评价、技能训练", "植入成功率、组织反应", "手术固定、立体定位、无菌台"],
    ],
    [2.9, 4.6, 4.2, 4.1],
    font=9.2,
    cap="表 6  按目的分类的实验、读出与装置需求",
)

h2("6.4  目的与伦理终点")
body(
    "无论目的如何，“能观察到什么”都必须以“动物能承受什么”为界。实验方案应预先设定人道终点（如体重下降超过 20%、"
    "无法进食饮水、持续疼痛或瘫痪）、麻醉与镇痛方案，以及通过预实验确定样本量以减少动物用量。装置的设计若能缩短"
    "操作时间、降低约束强度，本身就是伦理审查中的加分项。"
)

# ================================================================ 7
h1("7  选型、验证与失效控制")

h2("7.1  选型路径")
body(
    "选型应按“停留时间—暴露部位—精度要求—环境控制”的顺序进行，而不是按品牌或习惯："
)
bullet("数天至数月、仅需给药与观察 → IVC 笼盒加分档固定器；重点在微环境与笼位随机化。")
bullet("数分钟至数小时、需尾部或腹侧可及 → 圆筒式或平板式固定器加保温；重点在筒径分档与时长管理。")
bullet("需颅骨坐标或慢性植入 → 立体定位仪加麻醉面罩与术后保温；重点在零点校准与误差预算。")
bullet("需纵向成像 → 非磁性动物床、线圈、门控与基准标记；重点在体位重复性与生理监测。")

h2("7.2  验证清单")
body("装置到货或改造后，应完成以下验证并留存记录，作为数据可比性的前提：")
bullet("**几何**：用标准针或坐标纸检验三轴读数；五次归零重复性；耳杆左右对称性。")
bullet("**气路**：压降或流量计检验密封；麻醉面罩与管路的死腔测量。")
bullet("**通风**：风速仪加烟雾笔观察气流组织；笼内换气与层间一致性。")
bullet("**清洁**：目视加 ATP 或蛋白残留检测；灭菌验证使用生物指示剂。")
bullet("**福利**：体态、呼吸、活动、伤口与体重的评分表，作为操作与终点的判据。")

h2("7.3  失效模式与对策")
body(
    "把常见的失效模式列成表，可以在采购验收与日常巡检中逐项核对（表 7）。这些失效大多不会导致设备“停机”，"
    "而是让数据缓慢偏离，因而更难发现。"
)
make_table(
    ["失效模式", "后果", "预防与对策"],
    [
        ["供气嘴密封圈老化", "笼内换气不足、交叉污染", "定期更换；压降测试；巡检记录"],
        ["滤膜盖受潮或堵塞", "换气阻力升高、二氧化碳蓄积", "规定更换周期；目视与压差检查"],
        ["笼内冷凝", "垫料潮湿、皮肤与呼吸道问题", "湿度控制；垫料更换频次"],
        ["耳杆左右不对称", "中线偏移、双侧坐标不一致", "对称性校准；中线标记复核"],
        ["鼻夹压力过大", "气道梗阻、黏膜发绀", "压力限位；术中观察呼吸"],
        ["加热垫失效", "低体温、苏醒延迟", "体温反馈控制；双探头冗余"],
        ["麻醉废气泄漏", "操作者长期暴露", "负压回收；定期检漏；职业监测"],
        ["固定件含铁磁材料", "MRI 伪影、位移风险", "建立非磁性材料清单；入场前磁检"],
    ],
    [4.6, 5.4, 5.6],
    font=9.5,
    cap="表 7  放置装置的常见失效模式与对策",
)

# ================================================================ 8
h1("8  结论")
body(
    "（1）放置装置是实验变量，而不是背景设备。约束强度对应应激水平，几何精度对应坐标误差，环境控制对应表型漂移；"
    "三者都会进入最终数据。"
)
body(
    "（2）饲养类的核心是微环境的一致性与笼位效应的控制；保定类的核心是按体重分档、控制时长与保温；定位类的核心是"
    "零点、颅骨水平与误差预算。三类装置共享同一套评价语言，即本文的六维框架。"
)
body(
    "（3）需要小鼠的实验可按目的归为药效与药代、神经科学、疾病模型、影像、毒理与安全性评价、免疫与疫苗、遗传繁育、"
    "行为学以及器械与教学九类；每类对装置的结构需求不同，选型应从“暴露部位、精度、时长”出发，而不是从型号出发。"
)
body(
    "（4）3R 不是附加条款。装置的可调性与标准化本身，就是减少动物用量、提高数据可重复性的手段；把装置纳入实验设计的"
    "早期阶段，比在采购阶段补救更经济。"
)

# ================================================================ 参考
p = doc.add_paragraph()
p.add_run().add_break(WD_BREAK.PAGE)
h1("参考文献与标准")
refs = [
    "GB 14925《实验动物 环境及设施》（现行版本）.",
    "GB/T 35892《实验动物 福利伦理审查指南》.",
    "Percie du Sert N, Hurst V, Ahluwalia A, et al. The ARRIVE guidelines 2.0: updated guidelines for reporting animal research[J]. PLoS Biology, 2020, 18(7): e3000410.",
    "Paxinos G, Franklin K B J. The Mouse Brain in Stereotaxic Coordinates[M]. Academic Press.",
    "AVMA Guidelines for the Euthanasia of Animals（现行版本）. American Veterinary Medical Association.",
    "Russell W M S, Burch R L. The Principles of Humane Experimental Technique[M]. London: Methuen, 1959.",
    "ISO 10993 系列. Biological evaluation of medical devices.",
]
for i, ref in enumerate(refs, 1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.35
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.left_indent = Cm(0.95)
    pf.first_line_indent = Cm(-0.75)
    add_rich(p, "[%d] %s" % (i, ref), size=9.5, color=RGBColor(0x33, 0x3D, 0x47))

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(14)
p.paragraph_format.line_spacing = 1.35
add_rich(
    p,
    "说明：文中结构尺寸与运行参数为同类设备的工程典型值，用于说明结构—功能关系；具体选型与验收应以设备说明书、"
    "现行国家标准及本机构实验动物福利伦理委员会的审查意见为准。",
    size=9,
    color=GRAY,
)

doc.save(OUT)
print(OUT)
