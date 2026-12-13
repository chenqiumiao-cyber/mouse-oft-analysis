# -*- coding: utf-8 -*-
"""Render PDF pages to PNG (PyMuPDF)."""
import os
import sys

import pymupdf

pdf = sys.argv[1]
outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
doc = pymupdf.open(pdf)
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=110)
    path = os.path.join(outdir, f"page{i+1}.png")
    pix.save(path)
    print(path, pix.width, pix.height)
doc.close()
