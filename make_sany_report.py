# -*- coding: utf-8 -*-
"""
生成《一块钢板与一台泵车——三一重工长沙18号工厂数字化转型调研报告》DOCX
"""
import copy
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ---------- 基本参数 ----------
FONT_CN = "宋体"
FONT_CN_HEAD = "微软雅黑"
FONT_EN = "Times New Roman"
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)      # 深蓝
ACCENT_HEX = "1F3A5F"
LIGHT_HEX = "EDF1F6"
GREEN = RGBColor(0x2E, 0x7D, 0x5B)
GRAY = RGBColor(0x59, 0x59, 0x59)

doc = Document()

# ---------- 页面 ----------
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.4)
sec.bottom_margin = Cm(2.2)
sec.left_margin = Cm(2.6)
sec.right_margin = Cm(2.4)

# ---------- 默认样式 ----------
normal = doc.styles["Normal"]
normal.font.name = FONT_EN
normal.font.size = Pt(12)
normal.font.color.rgb = RGBColor(0, 0, 0)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)

def set_run_font(run, cn=FONT_CN, en=FONT_EN, size=None, bold=None, color=None):
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)
    rfonts.set(qn("w:eastAsia"), cn)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color

def para(text="", style=None, size=12, bold=False, color=None, cn=FONT_CN,
         first_indent=None, align=None, before=0, after=0, spacing=1.5, keep=False):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if first_indent is not None:
        pf.first_line_indent = Pt(first_indent)
    if align is not None:
        p.alignment = align
    if keep:
        pf.keep_with_next = True
    if text:
        r = p.add_run(text)
        set_run_font(r, cn=cn, size=size, bold=bold, color=color)
    return p

def body(text, indent=True, size=12, spacing=1.5, after=0, before=0, bold=False):
    return para(text, size=size, bold=bold, first_indent=(24 if indent else 0),
                align=WD_ALIGN_PARAGRAPH.JUSTIFY, spacing=spacing, after=after, before=before)

def h1(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(17)
    pf.space_after = Pt(7)
    pf.line_spacing = 1.3
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, cn=FONT_CN_HEAD, en="Arial", size=16, bold=True, color=ACCENT)
    # 下边框
    pPr = p._element.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "10")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), ACCENT_HEX)
    pbdr.append(bottom)
    pPr.append(pbdr)
    return p

def h2(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.35
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, cn=FONT_CN_HEAD, en="Arial", size=13, bold=True, color=ACCENT)
    return p

def h3(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, cn=FONT_CN_HEAD, en="Arial", size=12, bold=True, color=RGBColor(0, 0, 0))
    return p

def shade_cell(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def set_cell_margins(table, top=60, bottom=60, left=90, right=90):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement("w:" + k)
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tblPr.append(mar)

def set_table_borders(table, color="B7C3D0", sz="6"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), sz)
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        borders.append(e)
    tblPr.append(borders)

def make_table(rows, widths_cm, header=True, font_size=10.5, align_center_cols=None,
               caption=None, source=None, merge_row_split=False):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(caption)
        set_run_font(r, cn=FONT_CN_HEAD, en="Arial", size=10.5, bold=True, color=ACCENT)

    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    set_cell_margins(table)
    # 禁止行内断页，允许整表跨页（跨页时表头自动重复）
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        trPr.append(cs)
    # 表头重复
    if header:
        trPr = table.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trPr.append(th)

    for i, row in enumerate(rows):
        # 行高
        trPr = table.rows[i]._tr.get_or_add_trPr()
        trH = OxmlElement("w:trHeight")
        trH.set(qn("w:val"), "320")
        trH.set(qn("w:hRule"), "atLeast")
        trPr.append(trH)
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.width = Cm(widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            is_head = header and i == 0
            if is_head:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                shade_cell(cell, ACCENT_HEX)
                r = p.add_run(str(val))
                set_run_font(r, cn=FONT_CN_HEAD, en="Arial", size=font_size, bold=True,
                             color=RGBColor(0xFF, 0xFF, 0xFF))
            else:
                if align_center_cols and j in align_center_cols:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                if i % 2 == 0:
                    shade_cell(cell, LIGHT_HEX)
                r = p.add_run(str(val))
                set_run_font(r, size=font_size, cn=FONT_CN)
                if j == 0:
                    r.font.bold = True

    # 列宽写入 grid
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.width = Cm(widths_cm[idx])

    # 合并被跨页拆开的数据行（正文渲染后首列常为空，仅有末列续行）
    if merge_row_split and len(rows) > 2:
        for i in range(1, len(table.rows)):
            cells = table.rows[i].cells
            first_text = cells[0].text.strip()
            if first_text == "" and i >= 2:
                for j in range(len(cells) - 1):
                    merged = table.cell(i - 1, j)
                    merged.merge(table.cell(i, j))
                merged_cell = table.cell(i - 1, 0)
                for p in merged_cell.paragraphs[1:]:
                    p._element.getparent().remove(p._element)
                merged_cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT

    if source:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(source)
        set_run_font(r, size=9, color=GRAY)
    return table

def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("— ")
    set_run_font(r1, size=9, color=GRAY)
    run = p.add_run()
    fldChar = OxmlElement("w:fldChar"); fldChar.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    fldEnd = OxmlElement("w:fldChar"); fldEnd.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar); run._r.append(instr); run._r.append(fldEnd)
    set_run_font(run, size=9, color=GRAY)
    r2 = p.add_run(" —")
    set_run_font(r2, size=9, color=GRAY)

add_page_number_footer(sec)

# =====================================================================
# 封面
# =====================================================================
COVER_FONT = "微软雅黑"

para("上海师范大学附属中学", size=15, bold=True, color=ACCENT,
     align=WD_ALIGN_PARAGRAPH.CENTER, before=18, after=2, cn=COVER_FONT, spacing=1.15)
para("长沙研学 · 课题研究报告", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER,
     after=46, spacing=1.15)

para("一块钢板，一台泵车", size=27, bold=True, color=ACCENT,
     align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=8, cn=COVER_FONT, spacing=1.1)
para("——三一重工长沙18号工厂数字化转型调研报告", size=14, bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, after=5, cn=COVER_FONT, spacing=1.2)
para("从重型离散制造的“最难自动化”处看数智化转型如何落地", size=10.5, color=GRAY,
     align=WD_ALIGN_PARAGRAPH.CENTER, after=34, spacing=1.2)

# 信息表（细边框）
info = [
    ("学　　校", "上海师范大学附属中学"),
    ("课题类别", "研学实践类课题"),
    ("调研地点", "长沙市 · 三一重工18号工厂"),
    ("调研时间", "2026年11月"),
    ("调研方式", "现场参观、讲解员答疑、文献研究"),
    ("报告字数", "约6300字（不含图表与文献）"),
]
t = doc.add_table(rows=len(info), cols=2)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
t.autofit = False
set_table_borders(t, color="D6DEE8", sz="4")
set_cell_margins(t, top=30, bottom=30, left=100, right=100)
for i, (k, v) in enumerate(info):
    for j, val in enumerate((k, v)):
        cell = t.cell(i, j)
        cell.width = Cm(3.6 if j == 0 else 9.0)
        p = cell.paragraphs[0]
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(val)
        set_run_font(r, cn=COVER_FONT, en=COVER_FONT, size=10.5,
                     bold=(j == 0), color=(GRAY if j == 0 else RGBColor(0, 0, 0)))

para("", size=10, before=26)
para("指导教师：________________", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=3, cn=COVER_FONT)
para("班　　级：________________", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=3, cn=COVER_FONT)
para("姓　　名：________________", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=3, cn=COVER_FONT)
para("2026年12月", size=10.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER,
     before=24, cn=COVER_FONT)

doc.add_page_break()

# =====================================================================
# 摘要
# =====================================================================
h1("摘　要")
body("本报告以三一重工长沙18号工厂为对象，考察工程机械这一典型重型离散制造行业的数字化转型路径。"
     "2026年11月，笔者随学校研学团进入18号工厂参观，结合现场观察、讲解员答疑与公开资料、学术文献，"
     "尝试回答三个问题：这座工厂的数字化究竟改了什么；它为什么能改成功；这种经验能不能被别处复制。")
body("调研发现，18号工厂的改造并不是简单地把工人换成机器人，而是沿着“感知—连接—决策”三层依次推进："
     "设备端密集加装传感器与视觉识别，网络端由5G专网和工业互联网平台把设备、仪表、摄像头连成一张网，"
     "决策端再由制造运营管理平台统一调度排产。支撑这套系统运转的，是产品模块化、工艺标准化和流程“四化”"
     "这些看上去并不“高科技”的基础工作。公开数据显示，改造后工厂产能提升123%，人员效率提升98%，"
     "单台泵车制造成本下降29%，钢板到整车的生产周期由31天缩短到12.7天。")
body("报告同时指出，这一模式存在明显的复制边界：百亿级投入、长期的数据积累、集团级平台支撑，"
     "普通制造企业很难照搬；公开数据在统计口径上也不完全一致，引用时需要谨慎。"
     "对上海这样的超大城市而言，更现实的借鉴也许不是再造一座“灯塔工厂”，"
     "而是从设备联网、单点数据采集这些“小事”做起，先把生产过程中的不确定性变成可记录、可分析的问题。")

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(14)
p.paragraph_format.line_spacing = 1.5
r = p.add_run("关键词：")
set_run_font(r, cn=FONT_CN_HEAD, size=11, bold=True)
r = p.add_run("三一重工；数字化转型；灯塔工厂；工业互联网；重型离散制造")
set_run_font(r, size=11)

# =====================================================================
# 一、问题的提出
# =====================================================================
h1("一、问题的提出")
body("去长沙之前，我对工程机械工厂的想象还停留在纪录片里：巨大的厂房、飞溅的焊花、"
     "工人戴着面罩蹲在钢板上作业。所以当讲解员说这里“每45分钟下线一台泵车”时，"
     "我第一反应是不太相信——一台泵车几十米长，臂架展开有86米，怎么可能像造手机一样按节拍出货？")
body("真正走进18号工厂，疑问并没有立刻消失，反而变得更具体了。厂房确实很大，十万平方米，"
     "走一圈要不少时间；但里面的人比我想象的少得多，很多工位上只有屏幕和机械臂。"
     "有的区域安静得有点不真实，只有传送带和自动搬运车在动。讲解员指着上方的一块大屏说，"
     "整个工厂的设备状态、生产进度、质量数据都在这上面。我盯着看了一会儿，"
     "说实话并没有完全看懂，但能感觉到：这个工厂的“眼睛”和“神经”比人多。")
body("这也正是我选择这个题目的原因。工程机械是典型的离散制造，多品种、小批量，零件动辄几吨重，"
     "产品型号差异大，被业内称为“钢铁裁缝”。汽车和电子行业的自动化流水线已经比较成熟，"
     "但把这套逻辑搬到重型装备上，难度完全不是一个量级。三一重工偏偏是在这个“最难自动化”的领域里，"
     "做出了全球重工行业第一座和第二座世界经济论坛“灯塔工厂”。")
body("另一个促使我关注它的细节，是三一集团董事长梁稳根2018年在全国两会“代表通道”上说的一句话："
     "“要么‘翻身’，要么‘翻船’。”他把数字化转型说成一件没有退路的事。"
     "这句话后来被媒体反复引用，也让我好奇：一家做混凝土机械的企业，为什么要把话说得这么重？"
     "八年过去，它到底“翻”成了什么样？")
body("本报告想弄清楚三件事：第一，18号工厂的数字化具体改了什么，哪些是我们能亲眼看到的；"
     "第二，这些改动为什么能带来效率上的变化，背后的条件是什么；第三，这套经验有没有边界，"
     "对上海这样的城市制造业有没有参考价值。")

# =====================================================================
# 二、调研设计
# =====================================================================
h1("二、调研设计与资料来源")
h2("（一）调研对象与过程")
body("调研对象为三一重工长沙产业园内的18号工厂。该厂2019年启动“灯塔工厂”建设，2020年达产，"
     "2022年10月入选世界经济论坛（WEF）全球制造业“灯塔工厂”名单，"
     "是继北京桩机工厂之后全球重工行业第二座获此认证的工厂。")
body("2026年11月，笔者随学校研学团进入厂区，先后参观了三一展览馆和18号工厂的部分生产区域，"
     "全程约两小时，其中在厂房内停留约一小时。参观路线覆盖下料、焊接、机加、装配和物流几个环节，"
     "但没有进入集中控制室，也没有接触企业未公开的生产数据。现场由讲解员带队，"
     "参观结束后有约二十分钟的集中答疑。")
h2("（二）方法组合")
body("受条件限制，本报告没有采用严格的问卷调查或深度访谈，而是把三种方法拼在一起用：")
body("一是现场观察。重点记录能直接看到的东西，比如设备密度、人员分布、屏幕显示的内容、"
     "物流小车的运行方式。观察的局限很明显：只看了两个小时，只能看到“面子”，看不到“里子”；"
     "而且参观路线是设计好的，未必能代表工厂的全貌。这一点在后面分析时会尽量提醒自己。")
body("二是讲解员答疑。答疑内容主要涉及工艺环节、改造前后对比和工厂管理方式。"
     "讲解员的说法带有企业立场，不能当作中立事实，但可以提供理解现场的门槛性知识。")
body("三是文献与公开资料。包括三一重工2024年年度报告、世界经济论坛官网对18号工厂的入选评语、"
     "湖南省工信厅和主流媒体的报道，以及中国知网上以三一重工为案例的几篇期刊论文。"
     "这些材料互相印证，也互相矛盾——比如“自动化率”在不同报道里有76%、接近80%等不同说法，"
     "本报告在引用时会标明年份和出处，不做跨口径的简单比较。")
h2("（三）资料口径说明")
body("需要先说明一个容易混淆的地方。“每45分钟下线一台泵车”说的是产线稳定运行后的下线节拍，"
     "不是一块钢板45分钟就能变成整车；从钢板进厂到整车完成，改造后的周期是12.7天。"
     "另外，“灯塔工厂”是WEF与麦肯锡公司共同遴选的示范工厂，属于第三方评价，"
     "不是政府颁发的资质。把这两点搞清楚，后面的数据才好理解。")

# =====================================================================
# 三、现场看到的三层架构
# =====================================================================
h1("三、现场看到的：一条“会说话”的产线")
h2("（一）工厂的基本盘")
body("18号工厂建筑面积约10万平方米，主要生产泵车、拖泵、车载泵等混凝土机械，是亚洲最大的单体生产厂房之一。"
     "讲解员介绍，这里改造前也自动化，但更多是“单机自动化”——一台机器人干一道工序，工序之间靠人衔接。"
     "改造后最大的不同，是设备之间开始“说话”了。")
body("据三一公开的资料，厂房内布置了1540个传感器和200台全联网机器人，每天产生的数据超过30TB。"
     "30TB是什么概念，讲解员打了个比方：相当于一座20万人口的县城一天产生的手机网络流量。"
     "这个比方不一定严谨，但确实帮助我理解了“数据密度”这件事——在这样一个钢铁堆里，"
     "数据的产生量已经接近一座小城市。")
h2("（二）感知层：让设备“有感觉”")
body("参观时最直观的感受是，工厂里“多余”的东西很少。钢板从入库开始就带一张专属“身份证”，"
     "二维码或RFID标签跟着它走完全程，每经过一道工序就刷一次。讲解员说，靠这张“身份证”，"
     "系统能知道这块钢板现在在哪、下一步该去哪、由哪台设备加工。")
body("下料环节的机器人和我想的不一样。我原以为切割就是一把刀走直线，实际上等离子切割机配有视觉识别，"
     "能根据钢板的形状和套料方案自动调整路径，切完由机械臂分拣、码放。公开报道称，"
     "这一环节的切割精度可以做到1毫米级，材料利用率也有明显提升。")
body("焊接是另一个让我印象深的环节。焊接工位基本看不到人，机械臂在夹具上作业，"
     "旁边有摄像头对着焊缝。讲解员说，视觉系统会识别气孔、偏焊、焊穿这些缺陷，"
     "发现问题就报警。这一点我一开始没想明白：焊接的弧光那么强，摄像头怎么看得清？"
     "后来查资料才知道，这类视觉检测往往在焊接过程中或焊后单独采集图像，并不完全依赖人眼可见光，"
     "具体方案属于企业的工艺细节，公开资料没有展开。")
h2("（三）连接层：把设备连成一张网")
body("第二层是网络。工厂里看不到网线，讲解员说用的是5G专网加工业以太网。"
     "这一层我在现场其实“看不见”，只能从结果倒推：如果设备没有联网，"
     "上面那块大屏不可能实时显示那么多台设备的状态。")
body("真正把三一各个工厂连起来的，是树根互联的“根云”工业互联网平台。"
     "树根互联2016年从三一内部孵化出来，根云平台最早是为了解决三一自己的设备运维问题——"
     "工程机械设备卖到全国各地甚至海外，出了故障要靠服务工程师跑现场，成本很高。"
     "把设备联网之后，很多问题可以远程诊断。湖南省政府网站2018年的一篇报道提到，"
     "三一的服务工程师数量从一万多名降到了约一千名，服务效率提升的同时，单次服务成本也下降了。"
     "这个细节让我意识到，三一的数字化不是从工厂车间开始的，而是从“卖出去的设备”开始的。")
h2("（四）决策层：给工厂装一个“大脑”")
body("第三层是决策。厂房上方的大屏滚动着各类数据，讲解员称之为“三现”数据——现场、现物、现实。"
     "按三一2024年年报的说法，工厂的决策核心是新一代制造运营管理平台（iMOM），"
     "它下面接着智能物流调度系统（iWMS）、多目标优化排程系统（APS3.0）和数字孪生系统，"
     "用算法对制造过程做实时仿真和优化。")
body("这部分是我看得最少、也最需要借助资料理解的部分。站在厂房里，我能看到屏幕和看板，"
     "但看不到背后的排产逻辑。年报里有一组数据可以作为旁证：这套系统让生产计划响应速度提升了6.7%，"
     "年度综合能耗降低了14.5%。数字不算惊人，但方向很清楚——决策正在从“人盯”转向“系统算”。")
doc.add_page_break()
h2("（五）工艺环节的智能化分布")
body("把现场看到的和公开资料对照，18号工厂的九大工艺、32个典型场景基本都已实现智能化作业。"
     "下面这张表是我根据参观路线和公开报道整理的，其中“现场观感”一栏是主观记录，仅供参考。")

make_table(
    [
        ["工艺环节", "主要数字化手段", "现场观感（笔者记录）"],
        ["下料", "视觉识别、AI套料、自动分拣", "几乎无人，机械臂完成分拣码放"],
        ["焊接", "全联网焊接机器人、视觉检测", "弧光很强，工位上没有工人"],
        ["机加", "柔性机加中心、数字孪生辅助", "阀块类零件混线加工，换型快"],
        ["装配", "自动化装配线、MOM统一调度", "大件吊装与小车配送交替"],
        ["物流", "AGV/端到端物流系统", "小车按固定路线往返，很少停顿"],
        ["质量", "在线检测、数据追溯", "各工位扫码，数据即时上传"],
    ],
    widths_cm=[2.6, 7.0, 6.4],
    align_center_cols=[0],
    caption="表1  18号工厂主要工艺环节的数字化手段",
    source="资料来源：根据现场参观记录、三一集团公开报道及《三一重工2024年年度报告》整理。"
)

# =====================================================================
# 四、柔性化：最难的那道题
# =====================================================================
h1("四、柔性化：重型制造最难的那道题")
body("如果只把18号工厂理解成“机器换人”，就低估了这件事的难度。真正难的地方，是柔性。")
body("工程机械是典型的多品种、小批量行业。同一条产线上，可能要生产臂架长度不同、底盘不同、"
     "泵送系统不同的各种泵车，产量从几百台到几千台不等。汽车厂可以用同一条线生产几十万台几乎一样的车，"
     "工程机械做不到。三一泵路事业部的工艺负责人在接受采访时说得很直白："
     "“最核心的就是柔性化怎么去突破。”")
body("18号工厂给出的答案，是把“刚性流水线”拆成“可重组的工位”。公开资料显示，"
     "改造后的两条总装线可以混装生产69种产品，整个工厂具备263种型号的生产能力。"
     "讲解员在装配区举过一个例子：过去换一个型号，工装、物料、程序都要重新调，"
     "停线时间很长；现在系统会提前把工单、物料和程序推到工位，换型时间被压得很短。")
body("柔性化的另一个前提是精度。讲解员提到，泵车转台重达2.6吨，无人组对焊接要求两个部件对齐的误差在0.1毫米以内。"
     "这个精度用普通机器人视觉很难稳定达到，三一的团队花了一个多月才攻克。"
     "我在现场看机械臂焊接时，其实分辨不出0.1毫米的差别，但这个数字让我明白："
     "所谓“智能”，很多时候是靠无数个这样不起眼的精度指标堆出来的。")
body("还有一个容易被忽略的细节：模块化。如果每台泵车的零部件都完全不一样，再强的算法也排不出最优产线。"
     "三一在推进数字化之前，先做了产品平台的梳理和零部件的标准化，"
     "把“千车千面”收敛成有限的产品族。这一步不上新闻，却是柔性生产能成立的前提。")
body("世界经济论坛给18号工厂的入选评语，恰好点出了上述几层意思：为应对重工行业市场的周期性波动、"
     "多品种小批量及重型部件生产的挑战，三一利用柔性自动化生产、人工智能和规模化的工业物联网，"
     "建立了数字化柔性的重型设备制造系统。评语里没有出现“机器人”这个词，反而反复强调“柔性”。")
body("回过头看，我在厂房里看到的那种“安静”，其实是柔性运转的结果。如果换型很慢、工序之间总要等，"
     "现场一定会堆满半成品和来回搬运的人；正因为排产、物料和程序都提前对齐了，"
     "工位之间才能衔接得这么快。也就是说，车间里的秩序不是管出来的，是先被算出来的。"
     "理解了这一层，再去看后面的效率数据，才不至于只看到几个百分比。")

# =====================================================================
# 五、成效与数据
# =====================================================================
doc.add_page_break()
h1("五、改造成效：一组需要小心解读的数据")
body("三一和多家媒体反复引用的一组对比数据，是理解改造成效最直接的入口。"
     "我把它们整理成表2，同时标注了口径，避免把不同年份、不同范围的数据混在一起。")

make_table(
    [
        ["指标", "改造前/对比基准", "改造后", "数据口径与出处"],
        ["产能", "—", "提升123%", "18号工厂，WEF入选评语（2022）"],
        ["人员效率", "—", "提升98%", "18号工厂，WEF入选评语（2022）"],
        ["单位制造成本", "—", "降低29%", "18号工厂，WEF入选评语（2022）"],
        ["生产周期", "约31天", "12.7天", "钢板进厂至整车完成，公开报道"],
        ["下线节拍", "—", "约45分钟/台", "产线稳定运行时的节拍，非整车周期"],
        ["关键工序无人化率", "—", "66%", "集团层面，2024年年报"],
        ["全员劳动生产率", "上年同期", "同比提升13%", "集团层面，2024年年报"],
        ["年度综合能耗", "上年同期", "降低14.5%", "集团层面，2024年年报"],
    ],
    widths_cm=[2.9, 3.2, 3.2, 6.7],
    align_center_cols=[1, 2],
    caption="表2  18号工厂及集团层面主要转型指标",
    merge_row_split=True,
    source="资料来源：世界经济论坛对三一重工长沙18号工厂的入选评语；《三一重工2024年年度报告》；"
           "湖南省工业和信息化厅及相关媒体报道。"
)

body("这组数据里，最打动我的不是123%，而是12.7天。产能和效率是结果，"
     "生产周期缩短才真正说明“流程被重新组织过”。一块钢板在工厂里待的时间从一个月压到不足两周，"
     "意味着等待、搬运、返工这些不创造价值的环节被大幅压缩了。这正是精益生产讲的东西，"
     "数字化只是让它变得更快、更准。")
body("不过，这组数据也有需要打问号的地方。第一，123%、98%、29%是WEF评语中的表述，"
     "评语本身是对企业申报材料的概括，具体的测算方法没有公开。第二，不同报道中“自动化率”"
     "出现过76%、接近80%等不同说法，统计年份和口径可能不同。第三，"
     "上述指标都是工厂层面的，不能直接推及三一整体；集团层面的数据要看年报，"
     "两者混用容易得出夸张的结论。")
body("还有一个容易被忽略的成本项：折旧。18号工厂的灯塔工厂项目投入约5亿元，突破55项关键技术。"
     "这笔钱摊到每一台泵车上，会抬高固定成本。也就是说，效率提升能不能转化为利润，"
     "还要看产能利用率和市场需求。工程机械是强周期行业，行业下行时，"
     "高固定成本的智能工厂反而可能承压。这一点在我看到的宣传材料里基本没有被提及。")

# =====================================================================
# 六、机制分析
# =====================================================================
h1("六、为什么能成：四个支撑条件")
body("把现场观察和文献放在一起看，18号工厂的转型不是一次“设备采购”，而是一组条件同时到位的结果。"
     "我把它归纳为四条，按重要性排序。")
h2("（一）产品与工艺先被“标准化”")
body("数字化系统再聪明，也只能在规则清晰的地方发挥作用。三一在改造前花了大量精力做产品平台梳理、"
     "零部件通用化和工艺标准化，把“多品种小批量”收敛成“有限品种、组合配置”。"
     "没有这一步，传感器采到的数据无法对齐，排产算法也无从优化。这一点在文献中被称为“流程四化”，"
     "是三一数字化战略的基础工程。")
h2("（二）数据是攒出来的，不是买出来的")
body("三一的物联网实践可以追溯到2008年，比“工业互联网”概念在国内流行早了近十年。"
     "2016年树根互联成立，把这套能力从集团内部剥离出来对外服务。到2018年，根云平台接入的设备已超过40万台；"
     "到2020年代中期，这个数字达到70万台量级。十八年的设备数据积累，"
     "让三一在做AI排产、预测性维护时，手里有别人没有的“燃料”。")
body("这一点对我触动挺大。我们平时谈数字化，容易把注意力放在“买了什么系统”上，"
     "但三一的例子说明，真正的壁垒是时间和数据。系统可以买，数据买不来。")
h2("（三）组织与流程跟着改")
body("梁稳根2018年提出的三条路径——核心业务全部在线上、全部管理流程靠软件、"
     "全流程高度信息化并实现与客户、代理商、供应商、员工的智能互联——本质上不是技术目标，而是组织目标。"
     "灯塔工厂建设涉及工艺、设备、IT、供应链多个部门，如果流程不改、权责不清，"
     "系统上线了也会退回到人工。三一为此成立了集团层面的流程信息化机构，"
     "把数字化从“IT部门的事”变成“一把手工程”。")
h2("（四）平台能力外溢，摊薄了投入")
body("树根互联把三一内部的工业互联网能力产品化，服务对象从三一扩展到其他制造企业。"
     "到2018年底，根云平台已覆盖61个细分行业、连接数千亿资产。"
     "这种“内部能力外部化”的做法，一方面让平台的研发投入有了更多分摊渠道，"
     "另一方面也把三一的管理经验带到了产业链上下游。三一还推动200余家供应商的1000余台设备联网，"
     "把数字化延伸到了供应链。")
body("这四条合起来，可以解释一个现象：为什么同样买了机器人、上了MES的企业，效果差别很大。"
     "设备是标品，标准、数据和组织却是非标品，后者才是分水岭。")

# =====================================================================
# 七、边界与问题
# =====================================================================
h1("七、这套经验复制起来难在哪")
body("参观过程中，讲解员提到一个细节：18号工厂的改造方案在集团内部推广时，也要“一厂一策”，"
     "不能照图纸复制。这提示我，灯塔工厂的经验是有边界的。")
h2("（一）投入门槛")
body("18号工厂单厂投入约5亿元，集团层面的数字化投入是百亿级。对年产值几千万元的中小制造企业来说，"
     "这个量级的投入不现实。即便只做设备联网，传感器、网关、网络改造和后续运维也是一笔持续支出，"
     "而且回报周期很难在短期内算清楚。")
h2("（二）规模门槛")
body("灯塔工厂的逻辑建立在“大批量、多品种”的基础上。产量太小，柔性产线的价值发挥不出来；"
     "产品太单一，标准化和自动化的收益也有限。三一能做到，很大程度上是因为它是行业龙头，"
     "有足够的订单密度来摊薄固定成本。")
h2("（三）人的门槛")
body("“少人化”不等于“无人化”。18号工厂仍然需要大量技术工人，只是岗位从“操作”转向了“监控、维护、调试”。"
     "讲解员说，工厂里最缺的不是普通操作工，而是既懂工艺又懂数据的复合型人才。"
     "对老员工来说，这种转变并不轻松；对企业来说，培训成本和时间成本都要算进去。"
     "这一点在媒体宣传中经常被“效率提升98%”这样的数字盖过去。")
h2("（四）数据与评价的门槛")
body("前文已经提到，公开数据的口径并不统一。企业在对外传播时倾向于选择最有利的口径，"
     "这在商业上可以理解，但对研究者来说是个陷阱。本报告在写作时尽量做到："
     "凡引用数据必注明出处和年份，凡涉及推断必说明依据，凡无法核实的说法不写成结论。")

# =====================================================================
# 八、结论与启示
# =====================================================================
h1("八、结论与几点思考")
body("这次调研让我对“数字化转型”这个词有了更具体的理解。它不是一个可以一次性完成的项目，"
     "更像是一场持续十几年的组织改造：先把产品和工艺标准化，再让设备联网，"
     "让数据积累起来，最后才轮到算法和智能。顺序反过来，往往做不成。")
body("具体到18号工厂，我的结论有三条。")
body("第一，数字化的核心不是“机器换人”，而是“把不确定性变成可管理的问题”。"
     "生产周期从31天压到12.7天，靠的不是某台机器人更快，而是等待和搬运被系统看见了、被优化掉了。")
body("第二，重型离散制造的智能化，难点在柔性而不在自动化。"
     "69种产品混线、263种型号能力、0.1毫米的组对精度，这些才是真正的门槛；"
     "机器人只是执行端，真正的功夫在工艺和算法里。")
body("第三，灯塔工厂的经验可以借鉴，但不能照搬。"
     "对绝大多数企业来说，更现实的路径是从单点做起：先把关键设备联上网，"
     "把质量数据留住，把一两个瓶颈工序的节拍算清楚。")
body("回到上海。上海提出要建设“智能工厂”，但上海的土地、人力成本都很高，"
     "制造业以高端装备、生物医药、集成电路为主，和长沙的工程机械集群不完全一样。"
     "我觉得三一经验里最可迁移的，不是那5个亿的投入，而是“先标准化、再数字化”的顺序，"
     "以及把设备数据当作长期资产来积累的耐心。这两点不需要百亿资金，却需要决策者忍住“一步到位”的冲动。")
body("最后说一点个人的变化。参观之前，我对制造业的印象是“传统”“体力活”；"
     "参观之后，我意识到最先进的工厂里，最稀缺的资源其实是懂工艺又懂数据的人。"
     "这让我重新想了想自己以后想学什么。这可能不算什么研究成果，"
     "但确实是这次研学带给我最实在的收获。")

# =====================================================================
# 参考文献
# =====================================================================
doc.add_page_break()
h1("参考文献")
refs = [
    "[1] 三一重工股份有限公司. 三一重工2024年年度报告[R]. 上海: 上海证券交易所, 2025.",
    "[2] 邓一平. 灯塔工厂建设赋能重型制造业企业效率研究——基于三一重工的纵向案例研究[J]. "
    "中小企业管理与科技, 2026(15).",
    "[3] 数字化转型赋能企业高质量发展——以三一重工为例[J]. 航空财会, 2024(4).",
    "[4] 栗晓云, 夏传信, 施建军. 数字技术驱动制造企业高质量发展战略研究——基于三一重工、特斯拉和酷特智能的多案例研究[J]. "
    "技术经济, 2023.",
    "[5] 杨佐弟. 数字化转型赋能制造业企业绩效提升的路径研究[J]. 现代营销(下), 2024(7): 56-58.",
    "[6] 世界经济论坛(WEF). 全球灯塔网络：三一重工长沙18号工厂入选评语[EB/OL]. (2022-10-11). "
    "https://www.weforum.org/.",
    "[7] 湖南省工业和信息化厅. 湖南再添世界级“灯塔工厂”[EB/OL]. (2022-10-12). "
    "http://gxt.hunan.gov.cn/gxt/xxgk_71033/gzdt/qyzx/202210/t20221012_29051749.html.",
    "[8] 三一集团. 全球重工行业再添灯塔工厂！三一重工悉数包揽[EB/OL]. (2022-10-10). "
    "https://www.sanygroup.com/activity/11371.html.",
    "[9] 湖南省人民政府. 树根互联：工业互联网“大玩家”[EB/OL]. (2018-01-08). "
    "http://www.hunan.gov.cn/hnyw/zwdt/201801/t20180108_4921189.html.",
]
for ref in refs:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(2)
    pf.left_indent = Pt(0)
    pf.first_line_indent = Pt(-21)
    r = p.add_run(ref)
    set_run_font(r, size=10.5)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.line_spacing = 1.4
r = p.add_run("说明：第[3]条文献在知网检索页未直接显示作者姓名，引用时请在知网页面核对作者信息后再补入；"
              "第[6]条为世界经济论坛官网评语，中文转引自三一集团公开报道。")
set_run_font(r, size=9, color=GRAY)

# =====================================================================
# 附录
# =====================================================================
doc.add_page_break()
h1("附录  调研提纲与现场记录摘选")
h2("附录一  现场调研提纲")
items = [
    "这座工厂是什么时候开始改造的？改造前的主要问题是什么？",
    "改造中最难的一个工艺环节是哪一个？为什么难？",
    "工厂里的数据都来自哪些设备？数据最终由谁使用？",
    "换型生产时，系统如何调度？换型大概需要多长时间？",
    "改造后哪些岗位消失了？哪些新岗位出现了？",
    "这套方案在集团其他工厂推广时，做过哪些调整？",
]
for i, it in enumerate(items, 1):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.left_indent = Pt(12)
    r = p.add_run(f"{i}. {it}")
    set_run_font(r, size=11)

h2("附录二  现场记录摘选")
notes = [
    "厂房空间感很强，走道宽，物料车和行人分流，没有想象中嘈杂。",
    "焊接区弧光很亮，但工位上没有工人，机械臂在夹具上完成组对和焊接。",
    "下料区的钢板按规格分区码放，机械臂抓取时有明显的视觉定位动作。",
    "大屏上的数字滚动很快，讲解员说这是“三现”数据，即现场、现物、现实。",
    "装配区的大件吊装和地面物流小车交替进行，节奏比预想的快。",
    "讲解员反复强调“柔性”而不是“无人”，这一点和我原先的预期不同。",
]
for n in notes:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.left_indent = Pt(12)
    p.paragraph_format.first_line_indent = Pt(-12)
    r = p.add_run("· " + n)
    set_run_font(r, size=11)

doc.save("三一重工数字化转型调研报告.docx")
print("saved")


