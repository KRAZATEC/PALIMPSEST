from pathlib import Path

import pymupdf
from PIL import Image

folder = Path("tmp/pdfs")
folder.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open("output/pdf/PALIMPSEST-report.pdf")
sheet = Image.new("RGB", (3 * 360, 2 * 510), "#dddddd")
for i, page in enumerate(doc):
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1.3, 1.3))
    pix.save(str(folder / f"{i}.png"))
    im = Image.open(folder / f"{i}.png")
    im.thumbnail((358, 508))
    sheet.paste(im, ((i % 3) * 360, i // 3 * 510))
sheet.save(folder / "check.png")
