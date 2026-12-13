# -*- coding: utf-8 -*-
"""Render a .docx to page PNGs via Word COM -> PDF -> PyMuPDF."""
import os
import sys

import pymupdf
import win32com.client as win32

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
docx = sys.argv[1]
outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(WS, "analysis", "render")
os.makedirs(outdir, exist_ok=True)
pdf = os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + ".pdf")

word = win32.Dispatch("Word.Application")
word.Visible = False
d = word.Documents.Open(os.path.abspath(docx), ReadOnly=True)
d.ExportAsFixedFormat(pdf, 17)  # wdExportFormatPDF
d.Close(False)
word.Quit()

doc = pymupdf.open(pdf)
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=110)
    path = os.path.join(outdir, f"page{i+1}.png")
    pix.save(path)
    print(path, pix.width, pix.height)
doc.close()
